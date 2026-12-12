import { QueryCache, QueryClient } from '@tanstack/react-query'

import { isApiError } from '../api'

export const sessionKey = ['auth', 'me'] as const

/**
 * Создать клиент TanStack Query с правилами приложения.
 *
 * Ошибки 4xx не повторяются: повтор не исправит неверный запрос.
 * Если любой запрос получил 401, сессия считается завершённой,
 * и защищённые маршруты отправляют пользователя на вход.
 */
export function createQueryClient(): QueryClient {
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({
      onError: (error) => {
        if (isApiError(error) && error.status === 401) {
          client.setQueryData(sessionKey, null)
        }
      },
    }),
    defaultOptions: {
      queries: {
        retry: (failureCount, error) => {
          if (isApiError(error) && error.status >= 400 && error.status < 500) return false
          return failureCount < 2
        },
        refetchOnWindowFocus: false,
      },
      mutations: { retry: false },
    },
  })
  return client
}
