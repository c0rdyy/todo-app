import { screen, waitFor } from '@testing-library/react'

import { apiError, installFakeApi } from '../../test/fakeApi'
import { createTasksBackend } from '../../test/fakeTasks'
import { renderApp } from '../../test/render'

function patchCalls(calls: { method: string }[]) {
  return calls.filter((call) => call.method === 'PATCH')
}

describe('редактирование', () => {
  it('двойной клик открывает поле, Enter сохраняет на сервере', async () => {
    const backend = createTasksBackend(['Купить молко'])
    const { calls } = installFakeApi(backend.routes())
    const { user } = renderApp('/')

    await user.dblClick(await screen.findByText('Купить молко'))
    const editor = screen.getByRole('textbox', { name: 'Текст задачи' })
    expect(editor).toHaveFocus()
    expect(editor).toHaveValue('Купить молко')

    await user.clear(editor)
    await user.type(editor, '  Купить молоко  {Enter}')

    expect(screen.queryByRole('textbox', { name: 'Текст задачи' })).not.toBeInTheDocument()
    expect(screen.getByText('Купить молоко')).toBeInTheDocument()
    await waitFor(() => {
      expect(backend.tasks[0]?.title).toBe('Купить молоко')
    })
    expect(patchCalls(calls)).toEqual([
      { method: 'PATCH', path: '/tasks/1', body: { title: 'Купить молоко' } },
    ])
    // Двойной клик по тексту не переключает выполнение.
    expect(screen.getByRole('checkbox', { name: 'Купить молоко' })).not.toBeChecked()
  })

  it('кнопка «Изменить» открывает поле и возвращает на себя фокус', async () => {
    installFakeApi(createTasksBackend(['Купить молоко']).routes())
    const { user } = renderApp('/')

    const button = await screen.findByRole('button', { name: 'Изменить задачу «Купить молоко»' })
    await user.click(button)
    expect(screen.getByRole('textbox', { name: 'Текст задачи' })).toHaveFocus()

    await user.keyboard('{Escape}')
    expect(
      screen.getByRole('button', { name: 'Изменить задачу «Купить молоко»' }),
    ).toHaveFocus()
  })

  it('Escape отменяет правку без запроса', async () => {
    const { calls } = installFakeApi(createTasksBackend(['Купить молоко']).routes())
    const { user } = renderApp('/')

    await user.dblClick(await screen.findByText('Купить молоко'))
    await user.type(screen.getByRole('textbox', { name: 'Текст задачи' }), ' и хлеб{Escape}')

    expect(screen.getByText('Купить молоко')).toBeInTheDocument()
    expect(patchCalls(calls)).toEqual([])
  })

  it('пустой текст не сохраняется, поле остаётся открытым', async () => {
    const { calls } = installFakeApi(createTasksBackend(['Купить молоко']).routes())
    const { user } = renderApp('/')

    await user.dblClick(await screen.findByText('Купить молоко'))
    const editor = screen.getByRole('textbox', { name: 'Текст задачи' })
    await user.clear(editor)
    await user.type(editor, '   {Enter}')

    expect(editor).toBeInTheDocument()
    expect(editor).toHaveAttribute('aria-invalid', 'true')
    expect(patchCalls(calls)).toEqual([])
  })

  it('потеря фокуса сохраняет, а неизменённый текст не отправляется', async () => {
    const backend = createTasksBackend(['Первая', 'Вторая'])
    const { calls } = installFakeApi(backend.routes())
    const { user } = renderApp('/')

    await user.dblClick(await screen.findByText('Первая'))
    await user.click(screen.getByLabelText('Новая задача'))
    expect(patchCalls(calls)).toEqual([])

    await user.dblClick(screen.getByText('Вторая'))
    await user.type(screen.getByRole('textbox', { name: 'Текст задачи' }), '!')
    await user.click(screen.getByLabelText('Новая задача'))
    await waitFor(() => {
      expect(backend.tasks[1]?.title).toBe('Вторая!')
    })
  })

  it('возвращает прежний текст, если сервер отказал', async () => {
    installFakeApi({
      ...createTasksBackend(['Купить молоко']).routes(),
      'PATCH /tasks/1': () => apiError(422, 'invalid_task_title', 'Текст задачи не может быть пустым'),
    })
    const { user } = renderApp('/')

    await user.dblClick(await screen.findByText('Купить молоко'))
    await user.type(screen.getByRole('textbox', { name: 'Текст задачи' }), ' и хлеб{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent('Текст задачи не может быть пустым')
    expect(screen.getByText('Купить молоко')).toBeInTheDocument()
  })
})
