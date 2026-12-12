import { useNavigate } from 'react-router'

import { AuthForm } from './AuthForm'
import { useRegister } from './session'

export function RegisterPage() {
  const register = useRegister()
  const navigate = useNavigate()

  return (
    <AuthForm
      title="Регистрация"
      submitLabel="Создать аккаунт"
      pendingLabel="Создаём…"
      checkPasswordLength
      isPending={register.isPending}
      serverError={register.error?.message ?? null}
      onSubmit={(credentials) => {
        register.mutate(credentials, {
          onSuccess: () => void navigate('/', { replace: true }),
        })
      }}
      footer={{ text: 'Уже есть аккаунт?', linkLabel: 'Войти', to: '/login' }}
    />
  )
}
