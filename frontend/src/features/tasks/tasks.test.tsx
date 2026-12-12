import { screen, waitFor, within } from '@testing-library/react'

import { apiError, installFakeApi, json } from '../../test/fakeApi'
import { createTasksBackend, testUser } from '../../test/fakeTasks'
import { renderApp } from '../../test/render'

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((res) => {
    resolve = res
  })
  return { promise, resolve }
}

function taskTitles() {
  const list = screen.queryByRole('list', { name: 'Задачи' })
  if (!list) return []
  return within(list)
    .getAllByRole('listitem')
    .map((item) => item.textContent)
}

describe('список задач', () => {
  it('показывает загрузку, а затем задачи по порядку', async () => {
    installFakeApi(createTasksBackend(['Купить молоко', 'Позвонить маме']).routes())

    renderApp('/')

    expect(await screen.findByText('Загружаем задачи…')).toBeInTheDocument()
    await waitFor(() => {
      expect(taskTitles()).toEqual(['Купить молоко', 'Позвонить маме'])
    })
  })

  it('показывает пустое состояние', async () => {
    installFakeApi(createTasksBackend().routes())

    renderApp('/')

    expect(await screen.findByText('Задач пока нет')).toBeInTheDocument()
  })

  it('показывает ошибку загрузки и загружает снова по кнопке', async () => {
    const backend = createTasksBackend(['Купить молоко'])
    let failures = 1
    installFakeApi({
      ...backend.routes(),
      'GET /tasks': (request) => {
        if (failures-- > 0) return apiError(400, 'http_error', 'Сервер занят')
        return backend.routes()['GET /tasks']?.(request) ?? json(500, {})
      },
    })
    const { user } = renderApp('/')

    expect(await screen.findByText(/Не удалось загрузить задачи/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Повторить' }))

    await waitFor(() => {
      expect(taskTitles()).toEqual(['Купить молоко'])
    })
  })
})

describe('добавление', () => {
  it('добавляет задачу по Enter в конец списка и очищает поле', async () => {
    const backend = createTasksBackend(['Первая'])
    const { calls } = installFakeApi(backend.routes())
    const { user } = renderApp('/')
    await screen.findByText('Первая')

    const input = screen.getByLabelText('Новая задача')
    await user.type(input, '  Вторая  {Enter}')

    expect(input).toHaveValue('')
    await waitFor(() => {
      expect(taskTitles()).toEqual(['Первая', 'Вторая'])
    })
    expect(calls.find((call) => call.method === 'POST')?.body).toEqual({ title: 'Вторая' })
    expect(backend.tasks.map((task) => task.title)).toEqual(['Первая', 'Вторая'])
  })

  it('добавляет задачу кнопкой', async () => {
    installFakeApi(createTasksBackend().routes())
    const { user } = renderApp('/')
    await screen.findByText('Задач пока нет')

    await user.type(screen.getByLabelText('Новая задача'), 'Купить молоко')
    await user.click(screen.getByRole('button', { name: 'Добавить' }))

    expect(await screen.findByText('Купить молоко')).toBeInTheDocument()
  })

  it('не отправляет пустой текст и текст из пробелов', async () => {
    const { calls } = installFakeApi(createTasksBackend().routes())
    const { user } = renderApp('/')
    await screen.findByText('Задач пока нет')
    const button = screen.getByRole('button', { name: 'Добавить' })

    expect(button).toBeDisabled()
    await user.type(screen.getByLabelText('Новая задача'), '   {Enter}')

    expect(button).toBeDisabled()
    expect(calls.some((call) => call.method === 'POST')).toBe(false)
  })

  it('показывает задачу сразу, до ответа сервера', async () => {
    const backend = createTasksBackend()
    const gate = deferred<undefined>()
    const create = backend.routes()['POST /tasks']
    installFakeApi({
      ...backend.routes(),
      'POST /tasks': async (request) => {
        await gate.promise
        return create ? create(request) : json(500, {})
      },
    })
    const { user } = renderApp('/')
    await screen.findByText('Задач пока нет')

    await user.type(screen.getByLabelText('Новая задача'), 'Купить молоко{Enter}')

    const item = await screen.findByText('Купить молоко')
    expect(item.closest('li')).toHaveAttribute('aria-busy', 'true')
    expect(backend.tasks).toEqual([])
    gate.resolve(undefined)
    await waitFor(() => {
      expect(screen.getByText('Купить молоко').closest('li')).not.toHaveAttribute('aria-busy')
    })
  })

  it('убирает задачу и сообщает, если сервер отказал', async () => {
    installFakeApi({
      ...createTasksBackend().routes(),
      'POST /tasks': () => apiError(422, 'validation_error', 'Некорректные данные запроса'),
    })
    const { user } = renderApp('/')
    await screen.findByText('Задач пока нет')

    await user.type(screen.getByLabelText('Новая задача'), 'Купить молоко{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Не удалось сохранить изменение. Некорректные данные запроса',
    )
    expect(screen.getByText('Задач пока нет')).toBeInTheDocument()
  })
})

describe('отметка выполнения', () => {
  it('отмечает задачу и снимает отметку', async () => {
    const backend = createTasksBackend(['Купить молоко'])
    const { calls } = installFakeApi(backend.routes())
    const { user } = renderApp('/')

    const checkbox = await screen.findByRole('checkbox', { name: 'Купить молоко' })
    await user.click(checkbox)

    expect(checkbox).toBeChecked()
    expect(checkbox.closest('li')).toHaveAttribute('data-completed', 'true')
    await waitFor(() => {
      expect(backend.tasks[0]?.is_completed).toBe(true)
    })
    expect(calls.find((call) => call.method === 'PATCH')).toEqual({
      method: 'PATCH',
      path: '/tasks/1',
      body: { is_completed: true },
    })

    await user.click(checkbox)
    await waitFor(() => {
      expect(backend.tasks[0]?.is_completed).toBe(false)
    })
    expect(checkbox).not.toBeChecked()
  })

  it('возвращает отметку, если сервер отказал', async () => {
    installFakeApi({
      ...createTasksBackend(['Купить молоко']).routes(),
      'PATCH /tasks/1': () => apiError(404, 'task_not_found', 'Задача не найдена'),
    })
    const { user } = renderApp('/')

    const checkbox = await screen.findByRole('checkbox', { name: 'Купить молоко' })
    await user.click(checkbox)

    expect(await screen.findByRole('alert')).toHaveTextContent('Задача не найдена')
    expect(checkbox).not.toBeChecked()
  })
})

describe('удаление', () => {
  it('удаляет задачу из списка и на сервере', async () => {
    const backend = createTasksBackend(['Оставить', 'Удалить'])
    installFakeApi(backend.routes())
    const { user } = renderApp('/')
    await screen.findByText('Удалить')

    await user.click(screen.getByRole('button', { name: 'Удалить задачу «Удалить»' }))

    expect(screen.queryByText('Удалить')).not.toBeInTheDocument()
    await waitFor(() => {
      expect(backend.tasks.map((task) => task.title)).toEqual(['Оставить'])
    })
    expect(taskTitles()).toEqual(['Оставить'])
  })

  it('возвращает задачу, если удалить не удалось', async () => {
    installFakeApi({
      ...createTasksBackend(['Купить молоко']).routes(),
      'DELETE /tasks/1': () => new Response('', { status: 502 }),
    })
    const { user } = renderApp('/')

    await user.click(await screen.findByRole('button', { name: 'Удалить задачу «Купить молоко»' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Сервер ответил ошибкой 502')
    expect(screen.getByText('Купить молоко')).toBeInTheDocument()
  })
})

describe('сохранение', () => {
  it('после перезагрузки страницы список берётся с сервера', async () => {
    const backend = createTasksBackend()
    installFakeApi(backend.routes())
    const first = renderApp('/')
    await screen.findByText('Задач пока нет')
    await first.user.type(screen.getByLabelText('Новая задача'), 'Купить молоко{Enter}')
    await first.user.click(await screen.findByRole('checkbox', { name: 'Купить молоко' }))
    await waitFor(() => {
      expect(backend.tasks[0]?.is_completed).toBe(true)
    })
    first.unmount()

    // Новый рендер с чистым кэшем — то же, что перезагрузка вкладки.
    installFakeApi(backend.routes())
    renderApp('/')

    expect(await screen.findByRole('checkbox', { name: 'Купить молоко' })).toBeChecked()
  })

  it('401 при работе со списком возвращает на вход', async () => {
    installFakeApi({
      'GET /auth/me': () => json(200, testUser),
      'GET /tasks': () => apiError(401, 'invalid_token', 'Сессия недействительна, войдите снова'),
    })

    renderApp('/')

    expect(await screen.findByRole('heading', { name: 'Вход' })).toBeInTheDocument()
  })
})
