import { Outlet, useNavigate, useOutletContext } from 'react-router'

import type { User } from '../api'
import { useLogout } from '../features/auth/session'
import styles from './AppLayout.module.css'

/** Оболочка страниц для вошедшего пользователя: шапка с email и выходом. */
export function AppLayout() {
  const user = useOutletContext<User>()
  const logout = useLogout()
  const navigate = useNavigate()

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <span className={styles.logo}>Список задач</span>
        <div className={styles.account}>
          <span className={styles.email} title={user.email}>
            {user.email}
          </span>
          <button
            type="button"
            className={styles.logout}
            disabled={logout.isPending}
            onClick={() => {
              logout.mutate(undefined, {
                onSettled: () => void navigate('/login', { replace: true }),
              })
            }}
          >
            Выйти
          </button>
        </div>
      </header>
      <main className={styles.main}>
        <Outlet />
      </main>
    </div>
  )
}
