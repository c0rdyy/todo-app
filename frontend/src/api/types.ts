/** Типы данных API. Повторяют схемы ответов бэкенда (`schemas/*.py`). */

export interface User {
  id: number
  email: string
  created_at: string
}

export interface Task {
  id: number
  title: string
  is_completed: boolean
  position: number
  created_at: string
  updated_at: string
}

export interface Credentials {
  email: string
  password: string
}

export interface TaskPatch {
  title?: string
  is_completed?: boolean
}

/** Тело ошибки в едином формате бэкенда: `{"error": {...}}`. */
export interface ErrorBody {
  code: string
  message: string
  details: unknown
}
