/**
 * Поддельный бэкенд для тестов компонентов. Подменяет `fetch` и отвечает
 * по правилам, заданным в тесте, а все вызовы складывает в `calls`.
 */

export interface FakeRequest {
  method: string
  path: string
  body: unknown
}

type Handler = (request: FakeRequest) => Response | Promise<Response>

export function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

export function apiError(status: number, code: string, message: string): Response {
  return json(status, { error: { code, message, details: null } })
}

export function noContent(): Response {
  return new Response(null, { status: 204 })
}

export function installFakeApi(routes: Record<string, Handler>) {
  const calls: FakeRequest[] = []
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
    const request: FakeRequest = {
      method: init?.method ?? 'GET',
      path: url.replace(/^\/api\/v1/, ''),
      body: typeof init?.body === 'string' ? (JSON.parse(init.body) as unknown) : undefined,
    }
    calls.push(request)
    const handler = routes[`${request.method} ${request.path}`]
    if (!handler) return apiError(404, 'not_found', `Нет обработчика ${request.method} ${request.path}`)
    return handler(request)
  })
  vi.stubGlobal('fetch', fetchMock)
  return { calls }
}
