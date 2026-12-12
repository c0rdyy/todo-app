import type { Task } from '../api'
import { apiError, json, noContent } from './fakeApi'
import type { FakeRequest } from './fakeApi'

export const testUser = { id: 1, email: 'artem@example.com', created_at: '2026-12-12T13:00:00Z' }

/** Бэкенд задач в памяти: ведёт себя как настоящий API одного пользователя. */
export function createTasksBackend(initialTitles: string[] = [], completedTitles: string[] = []) {
  let nextId = 1
  const tasks: Task[] = []

  function add(title: string): Task {
    const now = new Date().toISOString()
    const task: Task = {
      id: nextId++,
      title,
      is_completed: false,
      position: tasks.length,
      created_at: now,
      updated_at: now,
    }
    tasks.push(task)
    return task
  }

  initialTitles.forEach(add)
  for (const title of completedTitles) add(title).is_completed = true

  function find(path: string): Task | undefined {
    const id = Number(path.split('/').at(-1))
    return tasks.find((task) => task.id === id)
  }

  const notFound = () => apiError(404, 'task_not_found', 'Задача не найдена')

  const routes: Record<string, (request: FakeRequest) => Response> = {
    'GET /auth/me': () => json(200, testUser),
    'GET /tasks': () => json(200, [...tasks]),
    'POST /tasks': (request) => {
      const { title } = request.body as { title: string }
      return json(201, add(title.trim()))
    },
    'PUT /tasks/order': (request) => {
      const { task_ids: ids } = request.body as { task_ids: number[] }
      const current = tasks.map((task) => task.id)
      const same = ids.length === current.length && [...ids].sort().join() === [...current].sort().join()
      if (!same) return apiError(409, 'task_order_mismatch', 'Список задач изменился, обновите страницу')
      tasks.sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id))
      tasks.forEach((task, position) => {
        task.position = position
      })
      return json(200, tasks.map((task) => ({ ...task })))
    },
    'DELETE /tasks/completed': () => {
      const completed = tasks.filter((task) => task.is_completed)
      for (const task of completed) tasks.splice(tasks.indexOf(task), 1)
      return json(200, { deleted_count: completed.length })
    },
  }

  /** Обработчики `/tasks/{id}` зависят от id, поэтому подключаются по каждой задаче. */
  function idRoutes(): Record<string, (request: FakeRequest) => Response> {
    const result: Record<string, (request: FakeRequest) => Response> = {}
    for (let id = 1; id < nextId + 5; id++) {
      result[`PATCH /tasks/${id}`] = (request) => {
        const task = find(request.path)
        if (!task) return notFound()
        Object.assign(task, request.body)
        return json(200, { ...task })
      }
      result[`DELETE /tasks/${id}`] = (request) => {
        const task = find(request.path)
        if (!task) return notFound()
        tasks.splice(tasks.indexOf(task), 1)
        return noContent()
      }
    }
    return result
  }

  return {
    tasks,
    routes: () => ({ ...routes, ...idRoutes() }),
  }
}
