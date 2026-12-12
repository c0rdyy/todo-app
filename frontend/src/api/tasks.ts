import { request } from './client'
import type { Task, TaskPatch } from './types'

export const tasksApi = {
  list: () => request<Task[]>('GET', '/tasks'),
  create: (title: string) => request<Task>('POST', '/tasks', { title }),
  update: (id: number, patch: TaskPatch) => request<Task>('PATCH', `/tasks/${id}`, patch),
  remove: (id: number) => request<undefined>('DELETE', `/tasks/${id}`),
  clearCompleted: () => request<{ deleted_count: number }>('DELETE', '/tasks/completed'),
  reorder: (taskIds: number[]) => request<Task[]>('PUT', '/tasks/order', { task_ids: taskIds }),
}
