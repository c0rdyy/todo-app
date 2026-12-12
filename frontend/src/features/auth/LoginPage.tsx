import { useLocation, useNavigate } from 'react-router'

import { AuthForm } from './AuthForm'
import { useLogin } from './session'

function redirectTarget(state: unknown): string {
  if (typeof state === 'object' && state !== null && 'from' in state) {
    const { from } = state
    if (typeof from === 'string' && from.startsWith('/')) return from
  }
  return '/'
}

export function LoginPage() {
  const login = useLogin()
  const navigate = useNavigate()
  const location = useLocation()

  return (
    <AuthForm
      title="Вход"
      submitLabel="Войти"
      pendingLabel="Входим…"
      checkPasswordLength={false}
      isPending={login.isPending}
      serverError={login.error?.message ?? null}
      onSubmit={(credentials) => {
        login.mutate(credentials, {
          onSuccess: () => void navigate(redirectTarget(location.state), { replace: true }),
        })
      }}
      footer={{ text: 'Нет аккаунта?', linkLabel: 'Зарегистрироваться', to: '/register' }}
    />
  )
}
