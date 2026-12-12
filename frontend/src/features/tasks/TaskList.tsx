import type { Task } from '../../api'
import { TaskItem } from './TaskItem'
import styles from './TaskList.module.css'

interface Props {
  tasks: Task[]
  onToggle: (task: Task) => void
  onRename: (task: Task, title: string) => void
  onRemove: (task: Task) => void
}

export function TaskList({ tasks, onToggle, onRename, onRemove }: Props) {
  return (
    <ul className={styles.list} aria-label="Задачи">
      {tasks.map((task) => (
        <TaskItem
          key={task.id}
          task={task}
          onToggle={onToggle}
          onRename={onRename}
          onRemove={onRemove}
        />
      ))}
    </ul>
  )
}
