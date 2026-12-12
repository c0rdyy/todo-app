import { useSortable } from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import { useEffect, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent } from 'react'

import type { Task } from '../../api'
import { isTemporary } from './queries'
import styles from './TaskItem.module.css'

/** Совпадает с ограничением длины заголовка на сервере. */
const TITLE_MAX_LENGTH = 500

interface Props {
  task: Task
  sortable: boolean
  onToggle: (task: Task) => void
  onRename: (task: Task, title: string) => void
  onRemove: (task: Task) => void
}

function Icon({ path }: { path: string }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
      <path
        d={path}
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

const TRASH = 'M4 7h16M10 11v6M14 11v6M5 7l1 12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2l1-12M9 7V4h6v3'
const GRIP = 'M9 5h.01M15 5h.01M9 12h.01M15 12h.01M9 19h.01M15 19h.01'
const PENCIL = 'M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16v4zM13.5 6.5l4 4'

interface EditorProps {
  title: string
  onSave: (title: string) => void
  onCancel: () => void
}

/**
 * Поле редактирования. Enter и потеря фокуса сохраняют, Escape отменяет.
 * Пустой текст не сохраняется: поле остаётся открытым и подсвечивается.
 */
function TitleEditor({ title, onSave, onCancel }: EditorProps) {
  const [value, setValue] = useState(title)
  const [invalid, setInvalid] = useState(false)
  // Escape и Enter закрывают поле, после чего браузер может прислать blur.
  // Флаг не даёт обработать одно завершение дважды.
  const finished = useRef(false)

  const finish = (action: () => void) => {
    if (finished.current) return
    finished.current = true
    action()
  }

  const submit = () => {
    const trimmed = value.trim()
    if (!trimmed) {
      setInvalid(true)
      return
    }
    finish(() => {
      if (trimmed === title) onCancel()
      else onSave(trimmed)
    })
  }

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter') {
      event.preventDefault()
      submit()
    } else if (event.key === 'Escape') {
      event.preventDefault()
      finish(onCancel)
    }
  }

  return (
    <input
      className={styles.editor}
      aria-label="Текст задачи"
      aria-invalid={invalid || undefined}
      maxLength={TITLE_MAX_LENGTH}
      value={value}
      // Поле открывается по действию пользователя, поэтому фокус в нём ожидаем.
      autoFocus
      onChange={(event) => {
        setValue(event.target.value)
        setInvalid(false)
      }}
      onKeyDown={onKeyDown}
      onBlur={() => {
        if (value.trim()) submit()
        else finish(onCancel)
      }}
    />
  )
}

/** Строка списка: чекбокс выполнения, текст с редактированием и удаление. */
export function TaskItem({ task, sortable, onToggle, onRename, onRemove }: Props) {
  // Пока сервер не вернул id, менять задачу нельзя: запросу некуда идти.
  const pending = isTemporary(task)
  const [editing, setEditing] = useState(false)
  const {
    attributes,
    listeners,
    setNodeRef,
    setActivatorNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({
    id: task.id,
    disabled: !sortable || editing,
    attributes: { roleDescription: 'перемещаемая задача' },
  })
  const dragStyle: CSSProperties = {
    transform: CSS.Translate.toString(transform),
    transition,
  }
  const editButton = useRef<HTMLButtonElement>(null)
  const wasEditing = useRef(false)

  // После закрытия поля возвращаем фокус на кнопку «Изменить»,
  // чтобы клавиатура не теряла место в списке.
  useEffect(() => {
    if (wasEditing.current && !editing) editButton.current?.focus()
    wasEditing.current = editing
  }, [editing])

  const startEditing = () => {
    if (!pending) setEditing(true)
  }

  return (
    <li
      ref={setNodeRef}
      style={dragStyle}
      className={styles.item}
      data-completed={task.is_completed}
      data-editing={editing || undefined}
      data-dragging={isDragging || undefined}
      aria-busy={pending || undefined}
    >
      {sortable && (
        // Перетаскивание начинается только с ручки, поэтому клики по
        // чекбоксу, тексту и кнопкам работают как обычно.
        <button
          ref={setActivatorNodeRef}
          type="button"
          className={styles.handle}
          disabled={editing}
          title="Перетащите, чтобы изменить порядок"
          {...attributes}
          {...listeners}
          aria-label={`Переместить задачу «${task.title}»`}
        >
          <Icon path={GRIP} />
        </button>
      )}
      <input
        className={styles.checkbox}
        type="checkbox"
        aria-label={task.title}
        checked={task.is_completed}
        disabled={pending || editing}
        onChange={() => {
          onToggle(task)
        }}
      />
      {editing ? (
        <TitleEditor
          title={task.title}
          onSave={(title) => {
            setEditing(false)
            onRename(task, title)
          }}
          onCancel={() => {
            setEditing(false)
          }}
        />
      ) : (
        // Текст не связан с чекбоксом через label: иначе двойной клик для
        // редактирования дважды переключал бы задачу.
        <span className={styles.title} onDoubleClick={startEditing}>
          {task.title}
        </span>
      )}
      {!editing && (
        <div className={styles.actions}>
          <button
            ref={editButton}
            type="button"
            className={styles.action}
            disabled={pending}
            aria-label={`Изменить задачу «${task.title}»`}
            title="Изменить"
            onClick={startEditing}
          >
            <Icon path={PENCIL} />
          </button>
          <button
            type="button"
            className={`${styles.action} ${styles.remove}`}
            disabled={pending}
            aria-label={`Удалить задачу «${task.title}»`}
            title="Удалить"
            onClick={() => {
              onRemove(task)
            }}
          >
            <Icon path={TRASH} />
          </button>
        </div>
      )}
    </li>
  )
}
