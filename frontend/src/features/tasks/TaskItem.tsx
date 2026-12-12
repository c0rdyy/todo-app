import type { Task } from '../../api'
import { isTemporary } from './queries'
import styles from './TaskItem.module.css'

interface Props {
  task: Task
  onToggle: (task: Task) => void
  onRemove: (task: Task) => void
}

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
      <path
        d="M4 7h16M10 11v6M14 11v6M5 7l1 12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2l1-12M9 7V4h6v3"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

/** Строка списка: чекбокс выполнения, текст и удаление. */
export function TaskItem({ task, onToggle, onRemove }: Props) {
  // Пока сервер не вернул id, менять задачу нельзя: запросу некуда идти.
  const pending = isTemporary(task)
  const checkboxId = `task-${task.id}`

  return (
    <li className={styles.item} data-completed={task.is_completed} aria-busy={pending || undefined}>
      <input
        id={checkboxId}
        className={styles.checkbox}
        type="checkbox"
        checked={task.is_completed}
        disabled={pending}
        onChange={() => {
          onToggle(task)
        }}
      />
      <label htmlFor={checkboxId} className={styles.title}>
        {task.title}
      </label>
      <button
        type="button"
        className={styles.remove}
        disabled={pending}
        aria-label={`Удалить задачу «${task.title}»`}
        title="Удалить"
        onClick={() => {
          onRemove(task)
        }}
      >
        <TrashIcon />
      </button>
    </li>
  )
}
