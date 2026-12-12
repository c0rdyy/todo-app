import { Navigate, Route, Routes } from 'react-router'

import { AppLayout } from './components/AppLayout'
import { LoginPage } from './features/auth/LoginPage'
import { RegisterPage } from './features/auth/RegisterPage'
import { GuestOnly, RequireAuth } from './features/auth/RequireAuth'
import { TasksPage } from './features/tasks/TasksPage'

/** Маршруты приложения. Провайдеры подключаются в `main.tsx`. */
export function App() {
  return (
    <Routes>
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<TasksPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
