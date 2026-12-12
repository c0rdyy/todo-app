import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'

import { tasksApi } from '../../api'
import type { Task, TaskPatch } from '../../api'

export const tasksKey = ['tasks'] as const

/** Временные задачи до ответа сервера получают отрицательные id. */
let nextTempId = -1

export function isTemporary(task: Task): boolean {
  return task.id < 0
}

export function useTasks() {
  return useQuery({ queryKey: tasksKey, queryFn: tasksApi.list })
}

interface Snapshot {
  previous: Task[] | undefined
}

/**
 * Подготовить оптимистичное изменение: остановить загрузку списка,
 * чтобы она не затёрла правку, запомнить текущий список для отката
 * и применить изменение к кэшу.
 */
async function applyOptimistic(
  queryClient: QueryClient,
  change: (tasks: Task[]) => Task[],
): Promise<Snapshot> {
  await queryClient.cancelQueries({ queryKey: tasksKey })
  const previous = queryClient.getQueryData<Task[]>(tasksKey)
  queryClient.setQueryData<Task[]>(tasksKey, (tasks = []) => change(tasks))
  return { previous }
}

function rollback(queryClient: QueryClient, snapshot: Snapshot | undefined) {
  if (snapshot) queryClient.setQueryData(tasksKey, snapshot.previous)
}

interface Options {
  /** Вызывается после отката, чтобы страница показала сообщение. */
  onError: (error: Error) => void
}

/**
 * Все изменения задач оптимистичные: интерфейс меняется сразу, а при
 * ошибке кэш возвращается к прежнему виду. После ответа список
 * перечитывается, чтобы совпасть с сервером.
 */
export function useTaskMutations({ onError }: Options) {
  const queryClient = useQueryClient()
  // Перечитываем список, только когда завершилось последнее изменение.
  // Иначе ответ сервера затёр бы оптимистичную правку, которая ещё в пути.
  const settle = async () => {
    if (queryClient.isMutating({ mutationKey: tasksKey }) === 1) {
      await queryClient.invalidateQueries({ queryKey: tasksKey })
    }
  }

  const create = useMutation({
    mutationKey: tasksKey,
    mutationFn: (title: string) => tasksApi.create(title),
    onMutate: (title) => {
      const now = new Date().toISOString()
      const temp: Task = {
        id: nextTempId--,
        title: title.trim(),
        is_completed: false,
        position: Number.MAX_SAFE_INTEGER,
        created_at: now,
        updated_at: now,
      }
      return applyOptimistic(queryClient, (tasks) => [...tasks, temp]).then((snapshot) => ({
        ...snapshot,
        tempId: temp.id,
      }))
    },
    onSuccess: (task, _title, context) => {
      queryClient.setQueryData<Task[]>(tasksKey, (tasks = []) =>
        tasks.map((item) => (item.id === context.tempId ? task : item)),
      )
    },
    onError: (error, _title, context) => {
      rollback(queryClient, context)
      onError(error)
    },
    onSettled: settle,
  })

  const update = useMutation({
    mutationKey: tasksKey,
    mutationFn: ({ id, patch }: { id: number; patch: TaskPatch }) => tasksApi.update(id, patch),
    onMutate: ({ id, patch }) =>
      applyOptimistic(queryClient, (tasks) =>
        tasks.map((task) => (task.id === id ? { ...task, ...patch } : task)),
      ),
    onError: (error, _variables, context) => {
      rollback(queryClient, context)
      onError(error)
    },
    onSettled: settle,
  })

  const remove = useMutation({
    mutationKey: tasksKey,
    mutationFn: (id: number) => tasksApi.remove(id),
    onMutate: (id) => applyOptimistic(queryClient, (tasks) => tasks.filter((task) => task.id !== id)),
    onError: (error, _id, context) => {
      rollback(queryClient, context)
      onError(error)
    },
    onSettled: settle,
  })

  const clearCompleted = useMutation({
    mutationKey: tasksKey,
    mutationFn: () => tasksApi.clearCompleted(),
    onMutate: () => applyOptimistic(queryClient, (tasks) => tasks.filter((task) => !task.is_completed)),
    onError: (error, _variables, context) => {
      rollback(queryClient, context)
      onError(error)
    },
    onSettled: settle,
  })

  const reorder = useMutation({
    mutationKey: tasksKey,
    mutationFn: (taskIds: number[]) => tasksApi.reorder(taskIds),
    onMutate: (taskIds) =>
      applyOptimistic(queryClient, (tasks) => {
        const byId = new Map(tasks.map((task) => [task.id, task]))
        return taskIds.flatMap((id, position) => {
          const task = byId.get(id)
          return task ? [{ ...task, position }] : []
        })
      }),
    onSuccess: (tasks) => {
      queryClient.setQueryData<Task[]>(tasksKey, tasks)
    },
    onError: (error, _taskIds, context) => {
      rollback(queryClient, context)
      onError(error)
    },
    onSettled: settle,
  })

  return {
    create: (title: string) => {
      create.mutate(title)
    },
    toggle: (task: Task) => {
      update.mutate({ id: task.id, patch: { is_completed: !task.is_completed } })
    },
    rename: (task: Task, title: string) => {
      update.mutate({ id: task.id, patch: { title: title.trim() } })
    },
    remove: (task: Task) => {
      remove.mutate(task.id)
    },
    clearCompleted: () => {
      clearCompleted.mutate()
    },
    /** Сохранить новый порядок. Передаётся полный список id, как требует API. */
    reorder: (taskIds: number[]) => {
      reorder.mutate(taskIds)
    },
  }
}
