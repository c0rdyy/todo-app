import {
  closestCenter,
  DndContext,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
} from '@dnd-kit/core'
import type { Announcements, DragEndEvent, Modifier, UniqueIdentifier } from '@dnd-kit/core'
import {
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable'

import type { Task } from '../../api'
import { reorderedIds } from './order'
import { TaskItem } from './TaskItem'
import styles from './TaskList.module.css'

interface Props {
  tasks: Task[]
  /** Можно ли менять порядок. Выключено в фильтрах и пока есть несохранённые задачи. */
  sortable: boolean
  onToggle: (task: Task) => void
  onRename: (task: Task, title: string) => void
  onRemove: (task: Task) => void
  onReorder: (taskIds: number[]) => void
}

/** Список сдвигается только по вертикали, в стороны задача не уезжает. */
const verticalOnly: Modifier = ({ transform }) => ({ ...transform, x: 0 })

const screenReaderInstructions = {
  draggable:
    'Чтобы переместить задачу, нажмите пробел или Enter. Стрелками вверх и вниз ' +
    'выберите новое место, пробелом или Enter положите задачу, Escape отменяет.',
}

function announcements(titleOf: (id: UniqueIdentifier) => string): Announcements {
  return {
    onDragStart: ({ active }) => `Задача «${titleOf(active.id)}» взята.`,
    onDragOver: ({ active, over }) =>
      over && over.id !== active.id
        ? `Задача «${titleOf(active.id)}» над задачей «${titleOf(over.id)}».`
        : undefined,
    onDragEnd: ({ active, over }) =>
      over && over.id !== active.id
        ? `Задача «${titleOf(active.id)}» перемещена на место задачи «${titleOf(over.id)}».`
        : `Задача «${titleOf(active.id)}» осталась на месте.`,
    onDragCancel: ({ active }) =>
      `Перемещение отменено, задача «${titleOf(active.id)}» на прежнем месте.`,
  }
}

export function TaskList({ tasks, sortable, onToggle, onRename, onRemove, onReorder }: Props) {
  const sensors = useSensors(
    // Небольшой порог, чтобы обычный клик по ручке не начинал перетаскивание.
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  )
  const ids = tasks.map((task) => task.id)
  const titleOf = (id: UniqueIdentifier) =>
    tasks.find((task) => task.id === id)?.title ?? String(id)

  const onDragEnd = ({ active, over }: DragEndEvent) => {
    if (!over) return
    const next = reorderedIds(ids, Number(active.id), Number(over.id))
    if (next) onReorder(next)
  }

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={closestCenter}
      modifiers={[verticalOnly]}
      accessibility={{ announcements: announcements(titleOf), screenReaderInstructions }}
      onDragEnd={onDragEnd}
    >
      <SortableContext items={ids} strategy={verticalListSortingStrategy} disabled={!sortable}>
        <ul className={styles.list} aria-label="Задачи">
          {tasks.map((task) => (
            <TaskItem
              key={task.id}
              task={task}
              sortable={sortable}
              onToggle={onToggle}
              onRename={onRename}
              onRemove={onRemove}
            />
          ))}
        </ul>
      </SortableContext>
    </DndContext>
  )
}
