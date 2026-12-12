import { useState } from 'react'
import type { SubmitEvent } from 'react'

import styles from './NewTaskForm.module.css'

export const TITLE_MAX_LENGTH = 500

interface Props {
  onCreate: (title: string) => void
}

/** Поле новой задачи. Enter или кнопка добавляют задачу и очищают поле. */
export function NewTaskForm({ onCreate }: Props) {
  const [title, setTitle] = useState('')
  const trimmed = title.trim()

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!trimmed) return
    onCreate(trimmed)
    setTitle('')
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      <label htmlFor="new-task" className="visually-hidden">
        Новая задача
      </label>
      <input
        id="new-task"
        className={styles.input}
        placeholder="Что нужно сделать?"
        autoComplete="off"
        maxLength={TITLE_MAX_LENGTH}
        value={title}
        onChange={(event) => {
          setTitle(event.target.value)
        }}
        autoFocus
      />
      <button className={styles.button} type="submit" disabled={!trimmed}>
        Добавить
      </button>
    </form>
  )
}
