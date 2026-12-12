import type { ErrorBody } from './types'

export const API_PREFIX = '/api/v1'

/** Коды ошибок, которые создаёт сам клиент, а не сервер. */
export const NETWORK_ERROR = 'network_error'
export const UNKNOWN_ERROR = 'unknown_error'

/**
 * Ошибка запроса к API.
 *
 * `code` стабилен и подходит для ветвлений в коде, `message` можно
 * показывать пользователю. `status` равен 0, если сервер не ответил.
 */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown

  constructor(status: number, body: ErrorBody) {
    super(body.message)
    this.name = 'ApiError'
    this.status = status
    this.code = body.code
    this.details = body.details
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError
}

type Method = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'

function isErrorBody(value: unknown): value is ErrorBody {
  if (typeof value !== 'object' || value === null) return false
  const candidate = value as Record<string, unknown>
  return typeof candidate.code === 'string' && typeof candidate.message === 'string'
}

/** Достать ошибку из ответа. Прокси или хостинг могут вернуть HTML вместо JSON. */
async function readError(response: Response): Promise<ApiError> {
  try {
    const payload = (await response.json()) as unknown
    if (typeof payload === 'object' && payload !== null && 'error' in payload) {
      const { error } = payload
      if (isErrorBody(error)) return new ApiError(response.status, error)
    }
  } catch {
    // Тело не JSON, ниже вернём общую ошибку.
  }
  return new ApiError(response.status, {
    code: UNKNOWN_ERROR,
    message: `Сервер ответил ошибкой ${response.status}`,
    details: null,
  })
}

/**
 * Отправить запрос к API и вернуть разобранный JSON.
 *
 * Сессия хранится в HttpOnly cookie, поэтому токен в заголовки не
 * добавляется: браузер отправит cookie сам, так как фронтенд и API
 * открываются с одного адреса.
 *
 * Тип ответа `T` не проверяется во время выполнения: клиент доверяет
 * контракту API, который покрыт тестами бэкенда.
 *
 * @throws {ApiError} Если сервер ответил ошибкой или не ответил вовсе.
 */
export async function request<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  const init: RequestInit = { method, credentials: 'same-origin', headers }
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }

  let response: Response
  try {
    response = await fetch(`${API_PREFIX}${path}`, init)
  } catch {
    throw new ApiError(0, {
      code: NETWORK_ERROR,
      message: 'Нет связи с сервером. Проверьте подключение к интернету',
      details: null,
    })
  }

  if (!response.ok) throw await readError(response)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}
