import type { Task } from '../../api'

export const FILTERS = ['all', 'active', 'completed'] as const
export type TaskFilter = (typeof FILTERS)[number]

export const FILTER_LABELS: Record<TaskFilter, string> = {
  all: 'Все',
  active: 'Активные',
  completed: 'Выполненные',
}

/** Имя параметра адреса, в котором живёт выбранный фильтр. */
export const FILTER_PARAM = 'filter'

/** Прочитать фильтр из адреса. Неизвестное значение означает «все». */
export function parseFilter(value: string | null): TaskFilter {
  return FILTERS.find((filter) => filter === value) ?? 'all'
}

export function applyFilter(tasks: readonly Task[], filter: TaskFilter): Task[] {
  switch (filter) {
    case 'active':
      return tasks.filter((task) => !task.is_completed)
    case 'completed':
      return tasks.filter((task) => task.is_completed)
    case 'all':
      return [...tasks]
  }
}
