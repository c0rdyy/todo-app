import { useState } from 'react'
import { useSearchParams } from 'react-router'

import type { Task } from '../../api'
import { applyFilter, FILTER_PARAM, parseFilter } from './filters'
import type { TaskFilter } from './filters'
import { NewTaskForm } from './NewTaskForm'
import { isTemporary, useTaskMutations, useTasks } from './queries'
import { TaskList } from './TaskList'
import styles from './TasksPage.module.css'
import { TasksToolbar } from './TasksToolbar'

const EMPTY_FILTER_TEXT: Record<Exclude<TaskFilter, 'all'>, string> = {
  active: 'Активных задач нет',
  completed: 'Выполненных задач пока нет',
}

/** Фильтр живёт в адресе, чтобы переживать перезагрузку и работать с «Назад». */
function useFilter() {
  const [params, setParams] = useSearchParams()
  const filter = parseFilter(params.get(FILTER_PARAM))
  const setFilter = (next: TaskFilter) => {
    setParams((current) => {
      const updated = new URLSearchParams(current)
      if (next === 'all') updated.delete(FILTER_PARAM)
      else updated.set(FILTER_PARAM, next)
      return updated
    })
  }
  return [filter, setFilter] as const
}

/** Страница списка задач: добавление, изменение, фильтры и состояния. */
export function TasksPage() {
  const tasks = useTasks()
  const [filter, setFilter] = useFilter()
  const [actionError, setActionError] = useState<string | null>(null)
  const actions = useTaskMutations({
    onError: (error) => {
      setActionError(`Не удалось сохранить изменение. ${error.message}`)
    },
  })

  return (
    <>
      <NewTaskForm
        onCreate={(title) => {
          setActionError(null)
          actions.create(title)
        }}
      />

      {actionError && (
        <div className={styles.alert} role="alert">
          <span>{actionError}</span>
          <button
            type="button"
            className={styles.alertClose}
            aria-label="Закрыть сообщение"
            onClick={() => {
              setActionError(null)
            }}
          >
            ×
          </button>
        </div>
      )}

      {tasks.isPending ? (
        <p className={styles.state} role="status">
          Загружаем задачи…
        </p>
      ) : tasks.isError ? (
        <div className={styles.state} role="alert">
          <p>Не удалось загрузить задачи. {tasks.error.message}</p>
          <button
            type="button"
            className={styles.retry}
            onClick={() => {
              void tasks.refetch()
            }}
          >
            Повторить
          </button>
        </div>
      ) : tasks.data.length === 0 ? (
        <div className={styles.state}>
          <p className={styles.emptyTitle}>Задач пока нет</p>
          <p>Добавьте первую задачу в поле выше</p>
        </div>
      ) : (
        <TasksView
          tasks={tasks.data}
          filter={filter}
          onFilterChange={setFilter}
          actions={actions}
        />
      )}
    </>
  )
}

interface ViewProps {
  tasks: Task[]
  filter: TaskFilter
  onFilterChange: (filter: TaskFilter) => void
  actions: ReturnType<typeof useTaskMutations>
}

function TasksView({ tasks, filter, onFilterChange, actions }: ViewProps) {
  const visible = applyFilter(tasks, filter)
  const completedCount = tasks.filter((task) => task.is_completed).length

  return (
    <>
      {filter !== 'all' && visible.length === 0 ? (
        <p className={styles.state}>{EMPTY_FILTER_TEXT[filter]}</p>
      ) : (
        <TaskList
          tasks={visible}
          // В фильтрах видна только часть задач, и перестановка среди них
          // перепутала бы порядок скрытых. Несохранённые задачи серверу ещё
          // неизвестны, поэтому их наличие тоже выключает перестановку.
          sortable={filter === 'all' && !tasks.some(isTemporary)}
          onReorder={actions.reorder}
          onToggle={actions.toggle}
          onRename={actions.rename}
          onRemove={actions.remove}
        />
      )}
      <TasksToolbar
        activeCount={tasks.length - completedCount}
        completedCount={completedCount}
        filter={filter}
        onFilterChange={onFilterChange}
        onClearCompleted={actions.clearCompleted}
      />
    </>
  )
}
