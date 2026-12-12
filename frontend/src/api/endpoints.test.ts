import { authApi } from './auth'
import { tasksApi } from './tasks'

const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => {
  fetchMock.mockReset()
  fetchMock.mockImplementation(() =>
    Promise.resolve(new Response(JSON.stringify({}), { status: 200 })),
  )
  vi.stubGlobal('fetch', fetchMock)
})

function lastCall(): { url: unknown; method: unknown; body: unknown } {
  const [url, init] = fetchMock.mock.calls.at(-1) ?? []
  return {
    url,
    method: init?.method,
    body: typeof init?.body === 'string' ? (JSON.parse(init.body) as unknown) : undefined,
  }
}

const credentials = { email: 'artem@example.com', password: 'secret-password' }

describe('эндпоинты', () => {
  it.each([
    ['register', () => authApi.register(credentials), 'POST', '/api/v1/auth/register', credentials],
    ['login', () => authApi.login(credentials), 'POST', '/api/v1/auth/login', credentials],
    ['logout', () => authApi.logout(), 'POST', '/api/v1/auth/logout', undefined],
    ['me', () => authApi.me(), 'GET', '/api/v1/auth/me', undefined],
    ['list', () => tasksApi.list(), 'GET', '/api/v1/tasks', undefined],
    ['create', () => tasksApi.create('Купить'), 'POST', '/api/v1/tasks', { title: 'Купить' }],
    [
      'update',
      () => tasksApi.update(7, { is_completed: true }),
      'PATCH',
      '/api/v1/tasks/7',
      { is_completed: true },
    ],
    ['remove', () => tasksApi.remove(7), 'DELETE', '/api/v1/tasks/7', undefined],
    ['clearCompleted', () => tasksApi.clearCompleted(), 'DELETE', '/api/v1/tasks/completed', undefined],
    ['reorder', () => tasksApi.reorder([3, 1]), 'PUT', '/api/v1/tasks/order', { task_ids: [3, 1] }],
  ])('%s', async (_name, call, method, url, body) => {
    await call()

    expect(lastCall()).toEqual({ url, method, body })
  })
})
