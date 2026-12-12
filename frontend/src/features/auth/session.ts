import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { authApi, isApiError } from '../../api'
import type { Credentials, User } from '../../api'
import { sessionKey } from '../../lib/queryClient'

/**
 * Узнать текущего пользователя по cookie сессии.
 *
 * 401 здесь не ошибка, а ответ «не вошёл», поэтому он превращается
 * в `null`. Остальные ошибки, например нет связи, пробрасываются.
 */
async function fetchSession(): Promise<User | null> {
  try {
    return await authApi.me()
  } catch (error) {
    if (isApiError(error) && error.status === 401) return null
    throw error
  }
}

/** Состояние сессии: пользователь, `null` для гостя, `undefined` пока грузится. */
export function useSession() {
  return useQuery({ queryKey: sessionKey, queryFn: fetchSession, staleTime: Infinity })
}

function useSignIn(action: (credentials: Credentials) => Promise<User>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: action,
    onSuccess: (user) => {
      // Данные прошлого пользователя не должны мелькнуть новому.
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== sessionKey[0] })
      queryClient.setQueryData(sessionKey, user)
    },
  })
}

export function useLogin() {
  return useSignIn(authApi.login)
}

export function useRegister() {
  return useSignIn(authApi.register)
}

export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: authApi.logout,
    // Даже если сервер не ответил, локально сессию лучше закрыть.
    onSettled: () => {
      queryClient.clear()
      queryClient.setQueryData(sessionKey, null)
    },
  })
}
