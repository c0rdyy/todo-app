import { Navigate, Outlet, useLocation } from 'react-router'

import { FullPageMessage } from '../../components/FullPageMessage'
import { useSession } from './session'

/** Пускает дальше только вошедшего пользователя, гостя отправляет на вход. */
export function RequireAuth() {
  const session = useSession()
  const location = useLocation()

  if (session.isPending) return <FullPageMessage>Загрузка…</FullPageMessage>
  if (session.isError) {
    return <FullPageMessage>Не удалось связаться с сервером. Обновите страницу</FullPageMessage>
  }
  if (session.data === null) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  return <Outlet context={session.data} />
}

/** Страницы входа и регистрации: вошедшего пользователя сразу ведут к задачам. */
export function GuestOnly() {
  const session = useSession()

  if (session.isPending) return <FullPageMessage>Загрузка…</FullPageMessage>
  if (session.data) return <Navigate to="/" replace />
  return <Outlet />
}
