import { screen, waitFor, within } from '@testing-library/react'

import { installFakeApi } from '../../test/fakeApi'
import { createTasksBackend } from '../../test/fakeTasks'
import { renderApp } from '../../test/render'

const ROW_HEIGHT = 50

function visibleTitles() {
  return within(screen.getByRole('list', { name: 'Задачи' }))
    .getAllByRole('listitem')
    .map((item) => item.textContent)
}

/**
 * В jsdom у всех элементов нулевые размеры, а клавиатурное перетаскивание
 * dnd-kit ищет соседей по координатам. Раскладываем строки списка друг
 * под другом, как в браузере.
 */
function layOutRows() {
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (
    this: HTMLElement,
  ) {
    const row = this.closest('li')
    const list = row?.parentElement
    const index = row && list ? Array.from(list.children).indexOf(row) : 0
    const top = index * ROW_HEIGHT
    return {
      x: 0,
      y: top,
      top,
      left: 0,
      width: 400,
      height: ROW_HEIGHT,
      right: 400,
      bottom: top + ROW_HEIGHT,
      toJSON: () => ({}),
    }
  })
}

describe('перетаскивание', () => {
  it('с клавиатуры переносит задачу и сохраняет порядок на сервере', async () => {
    layOutRows()
    const backend = createTasksBackend(['Первая', 'Вторая', 'Третья'])
    const { calls } = installFakeApi(backend.routes())
    const { user } = renderApp('/')
    await screen.findByText('Третья')

    screen.getByRole('button', { name: 'Переместить задачу «Первая»' }).focus()
    await user.keyboard(' ')
    await user.keyboard('{ArrowDown}')
    await user.keyboard('{ArrowDown}')
    await user.keyboard(' ')

    await waitFor(() => {
      expect(visibleTitles()).toEqual(['Вторая', 'Третья', 'Первая'])
    })
    await waitFor(() => {
      expect(backend.tasks.map((task) => task.title)).toEqual(['Вторая', 'Третья', 'Первая'])
    })
    expect(calls.filter((call) => call.method === 'PUT')).toEqual([
      { method: 'PUT', path: '/tasks/order', body: { task_ids: [2, 3, 1] } },
    ])
  })

  it('Escape отменяет перенос без запроса', async () => {
    layOutRows()
    const { calls } = installFakeApi(createTasksBackend(['Первая', 'Вторая']).routes())
    const { user } = renderApp('/')
    await screen.findByText('Вторая')

    screen.getByRole('button', { name: 'Переместить задачу «Первая»' }).focus()
    await user.keyboard(' ')
    await user.keyboard('{ArrowDown}')
    await user.keyboard('{Escape}')

    expect(visibleTitles()).toEqual(['Первая', 'Вторая'])
    expect(calls.filter((call) => call.method === 'PUT')).toEqual([])
  })

  it('новый порядок переживает перезагрузку', async () => {
    layOutRows()
    const backend = createTasksBackend(['Первая', 'Вторая'])
    installFakeApi(backend.routes())
    const first = renderApp('/')
    await screen.findByText('Вторая')

    screen.getByRole('button', { name: 'Переместить задачу «Вторая»' }).focus()
    await first.user.keyboard(' ')
    await first.user.keyboard('{ArrowUp}')
    await first.user.keyboard(' ')
    await waitFor(() => {
      expect(backend.tasks.map((task) => task.title)).toEqual(['Вторая', 'Первая'])
    })
    first.unmount()

    installFakeApi(backend.routes())
    renderApp('/')
    await screen.findByText('Первая')
    expect(visibleTitles()).toEqual(['Вторая', 'Первая'])
  })

  it('возвращает прежний порядок и показывает ошибку, если сервер отказал', async () => {
    layOutRows()
    const backend = createTasksBackend(['Первая', 'Вторая'])
    installFakeApi({
      ...backend.routes(),
      'PUT /tasks/order': () =>
        new Response(
          JSON.stringify({
            error: {
              code: 'task_order_mismatch',
              message: 'Список задач изменился, обновите страницу',
              details: null,
            },
          }),
          { status: 409, headers: { 'Content-Type': 'application/json' } },
        ),
    })
    const { user } = renderApp('/')
    await screen.findByText('Вторая')

    screen.getByRole('button', { name: 'Переместить задачу «Первая»' }).focus()
    await user.keyboard(' ')
    await user.keyboard('{ArrowDown}')
    await user.keyboard(' ')

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Список задач изменился, обновите страницу',
    )
    expect(visibleTitles()).toEqual(['Первая', 'Вторая'])
  })

  it('в фильтрах ручек перетаскивания нет', async () => {
    installFakeApi(createTasksBackend(['Активная'], ['Готовая']).routes())
    renderApp('/?filter=active')
    await screen.findByText('Активная')

    expect(screen.queryByRole('button', { name: /^Переместить задачу/ })).not.toBeInTheDocument()
  })
})
