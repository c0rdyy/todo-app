import { ApiError, NETWORK_ERROR, UNKNOWN_ERROR, isApiError, request } from './client'

const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => {
  fetchMock.mockReset()
  vi.stubGlobal('fetch', fetchMock)
})

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

async function catchError(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise
  } catch (error) {
    if (isApiError(error)) return error
    throw error
  }
  throw new Error('ожидалась ошибка')
}

describe('request', () => {
  it('отправляет JSON с префиксом и cookie того же адреса', async () => {
    fetchMock.mockResolvedValue(jsonResponse(201, { id: 1 }))

    const result = await request<{ id: number }>('POST', '/tasks', { title: 'Купить молоко' })

    expect(result).toEqual({ id: 1 })
    const [url, init] = fetchMock.mock.calls[0] ?? []
    expect(url).toBe('/api/v1/tasks')
    expect(init).toMatchObject({
      method: 'POST',
      credentials: 'same-origin',
      body: JSON.stringify({ title: 'Купить молоко' }),
      headers: { 'Content-Type': 'application/json' },
    })
  })

  it('не отправляет тело и Content-Type без данных', async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, []))

    await request('GET', '/tasks')

    const init = fetchMock.mock.calls[0]?.[1]
    expect(init?.body).toBeUndefined()
    expect(init?.headers).not.toHaveProperty('Content-Type')
  })

  it('возвращает undefined для 204', async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))

    await expect(request('DELETE', '/tasks/1')).resolves.toBeUndefined()
  })

  it('превращает единый формат ошибок в ApiError', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(404, {
        error: { code: 'task_not_found', message: 'Задача не найдена', details: null },
      }),
    )

    const error = await catchError(request('PATCH', '/tasks/7', { is_completed: true }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(404)
    expect(error.code).toBe('task_not_found')
    expect(error.message).toBe('Задача не найдена')
  })

  it('сохраняет details ошибки валидации', async () => {
    const details = [{ loc: ['body', 'title'], msg: 'too short' }]
    fetchMock.mockResolvedValue(
      jsonResponse(422, {
        error: { code: 'validation_error', message: 'Некорректные данные запроса', details },
      }),
    )

    const error = await catchError(request('POST', '/tasks', { title: '' }))

    expect(error.details).toEqual(details)
  })

  it('даёт общую ошибку, если тело ответа не JSON', async () => {
    fetchMock.mockResolvedValue(new Response('<html>Bad Gateway</html>', { status: 502 }))

    const error = await catchError(request('GET', '/tasks'))

    expect(error.status).toBe(502)
    expect(error.code).toBe(UNKNOWN_ERROR)
    expect(error.message).toBe('Сервер ответил ошибкой 502')
  })

  it('даёт общую ошибку, если JSON не в едином формате', async () => {
    fetchMock.mockResolvedValue(jsonResponse(500, { detail: 'boom' }))

    const error = await catchError(request('GET', '/tasks'))

    expect(error.code).toBe(UNKNOWN_ERROR)
  })

  it('сообщает об отсутствии связи', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))

    const error = await catchError(request('GET', '/tasks'))

    expect(error.status).toBe(0)
    expect(error.code).toBe(NETWORK_ERROR)
  })
})
