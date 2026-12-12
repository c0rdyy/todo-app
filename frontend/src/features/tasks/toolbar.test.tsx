import { screen, waitFor, within } from '@testing-library/react'

import { installFakeApi } from '../../test/fakeApi'
import { createTasksBackend } from '../../test/fakeTasks'
import { renderApp } from '../../test/render'

function visibleTitles() {
  const list = screen.queryByRole('list', { name: 'Задачи' })
  if (!list) return []
  return within(list)
    .getAllByRole('listitem')
    .map((item) => item.textContent)
}

function filterButton(name: string) {
  return within(screen.getByRole('group', { name: 'Показать задачи' })).getByRole('button', {
    name,
  })
}

describe('фильтры', () => {
  it('переключают список и записываются в адрес', async () => {
    installFakeApi(createTasksBackend(['Активная'], ['Готовая']).routes())
    const { user } = renderApp('/')
    await screen.findByText('Активная')
    expect(filterButton('Все')).toHaveAttribute('aria-pressed', 'true')

    await user.click(filterButton('Активные'))
    expect(visibleTitles()).toEqual(['Активная'])
    expect(screen.getByTestId('search')).toHaveTextContent('?filter=active')
    expect(filterButton('Активные')).toHaveAttribute('aria-pressed', 'true')

    await user.click(filterButton('Выполненные'))
    expect(visibleTitles()).toEqual(['Готовая'])
    expect(screen.getByTestId('search')).toHaveTextContent('?filter=completed')

    await user.click(filterButton('Все'))
    expect(visibleTitles()).toEqual(['Активная', 'Готовая'])
    expect(screen.getByTestId('search')).toBeEmptyDOMElement()
  })

  it('берутся из адреса при открытии страницы', async () => {
    installFakeApi(createTasksBackend(['Активная'], ['Готовая']).routes())
    renderApp('/?filter=completed')

    await screen.findByText('Готовая')
    expect(visibleTitles()).toEqual(['Готовая'])
    expect(filterButton('Выполненные')).toHaveAttribute('aria-pressed', 'true')
  })

  it('неизвестное значение в адресе показывает все задачи', async () => {
    installFakeApi(createTasksBackend(['Активная'], ['Готовая']).routes())
    renderApp('/?filter=wrong')

    await screen.findByText('Готовая')
    expect(visibleTitles()).toEqual(['Активная', 'Готовая'])
    expect(filterButton('Все')).toHaveAttribute('aria-pressed', 'true')
  })

  it('пустой результат фильтра показывает подсказку', async () => {
    installFakeApi(createTasksBackend(['Активная']).routes())
    renderApp('/?filter=completed')

    expect(await screen.findByText('Выполненных задач пока нет')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Задачи' })).not.toBeInTheDocument()
  })
})

describe('счётчик', () => {
  it('считает активные задачи со склонением', async () => {
    installFakeApi(createTasksBackend(['Первая', 'Вторая']).routes())
    const { user } = renderApp('/')

    expect(await screen.findByText('Осталось 2 задачи')).toBeInTheDocument()

    await user.click(screen.getByRole('checkbox', { name: 'Первая' }))
    expect(screen.getByText('Осталась 1 задача')).toBeInTheDocument()

    await user.click(screen.getByRole('checkbox', { name: 'Вторая' }))
    expect(screen.getByText('Все задачи выполнены')).toBeInTheDocument()
  })
})

describe('очистка выполненных', () => {
  it('кнопки нет, пока нет выполненных задач', async () => {
    installFakeApi(createTasksBackend(['Активная']).routes())
    renderApp('/')

    await screen.findByText('Активная')
    expect(screen.queryByRole('button', { name: 'Очистить выполненные' })).not.toBeInTheDocument()
  })

  it('удаляет выполненные задачи одним запросом', async () => {
    const backend = createTasksBackend(['Активная'], ['Готовая 1', 'Готовая 2'])
    const { calls } = installFakeApi(backend.routes())
    const { user } = renderApp('/')
    await screen.findByText('Готовая 1')

    await user.click(screen.getByRole('button', { name: 'Очистить выполненные' }))

    expect(visibleTitles()).toEqual(['Активная'])
    await waitFor(() => {
      expect(backend.tasks.map((task) => task.title)).toEqual(['Активная'])
    })
    expect(calls.filter((call) => call.method === 'DELETE')).toEqual([
      { method: 'DELETE', path: '/tasks/completed', body: undefined },
    ])
    expect(screen.queryByRole('button', { name: 'Очистить выполненные' })).not.toBeInTheDocument()
  })

  it('возвращает задачи, если сервер отказал', async () => {
    installFakeApi({
      ...createTasksBackend(['Активная'], ['Готовая']).routes(),
      'DELETE /tasks/completed': () => new Response('', { status: 503 }),
    })
    const { user } = renderApp('/')
    await screen.findByText('Готовая')

    await user.click(screen.getByRole('button', { name: 'Очистить выполненные' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Сервер ответил ошибкой 503')
    expect(visibleTitles()).toEqual(['Активная', 'Готовая'])
  })
})
