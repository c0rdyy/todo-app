import { formatRemaining } from './counter'
import { FILTER_LABELS, FILTERS } from './filters'
import type { TaskFilter } from './filters'
import styles from './TasksToolbar.module.css'

interface Props {
  activeCount: number
  completedCount: number
  filter: TaskFilter
  onFilterChange: (filter: TaskFilter) => void
  onClearCompleted: () => void
}

/** Счётчик активных задач, фильтры и очистка выполненных. */
export function TasksToolbar({
  activeCount,
  completedCount,
  filter,
  onFilterChange,
  onClearCompleted,
}: Props) {
  return (
    <div className={styles.toolbar}>
      <p className={styles.counter} aria-live="polite">
        {activeCount === 0 ? 'Все задачи выполнены' : formatRemaining(activeCount)}
      </p>

      <div className={styles.filters} role="group" aria-label="Показать задачи">
        {FILTERS.map((value) => (
          <button
            key={value}
            type="button"
            className={styles.filter}
            aria-pressed={filter === value}
            onClick={() => {
              onFilterChange(value)
            }}
          >
            {FILTER_LABELS[value]}
          </button>
        ))}
      </div>

      <div className={styles.clearSlot}>
        {completedCount > 0 && (
          <button type="button" className={styles.clear} onClick={onClearCompleted}>
            Очистить выполненные
          </button>
        )}
      </div>
    </div>
  )
}
