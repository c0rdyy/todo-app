import { useState } from 'react'

import { NewTaskForm } from './NewTaskForm'
import { useTaskMutations, useTasks } from './queries'
import { TaskList } from './TaskList'
import styles from './TasksPage.module.css'

/** Страница списка задач: добавление, отметка, удаление и состояния. */
export function TasksPage() {
  const tasks = useTasks()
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
        <TaskList
          tasks={tasks.data}
          onToggle={actions.toggle}
          onRename={actions.rename}
          onRemove={actions.remove}
        />
      )}
    </>
  )
}
