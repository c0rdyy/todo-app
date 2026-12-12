import { useId, useState } from 'react'
import type { SubmitEvent } from 'react'
import { Link } from 'react-router'

import type { Credentials } from '../../api'
import styles from './AuthForm.module.css'

export const PASSWORD_MIN_LENGTH = 8

interface Props {
  title: string
  submitLabel: string
  pendingLabel: string
  /** Проверять длину пароля. Нужна при регистрации, при входе только мешает. */
  checkPasswordLength: boolean
  isPending: boolean
  serverError: string | null
  onSubmit: (credentials: Credentials) => void
  footer: { text: string; linkLabel: string; to: string }
}

interface FieldErrors {
  email?: string
  password?: string
}

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validate(credentials: Credentials, checkPasswordLength: boolean): FieldErrors {
  const errors: FieldErrors = {}
  if (!EMAIL_PATTERN.test(credentials.email.trim())) {
    errors.email = 'Введите email, например name@example.com'
  }
  if (credentials.password.length === 0) {
    errors.password = 'Введите пароль'
  } else if (checkPasswordLength && credentials.password.length < PASSWORD_MIN_LENGTH) {
    errors.password = `Пароль должен быть не короче ${PASSWORD_MIN_LENGTH} символов`
  }
  return errors
}

/** Форма email и пароля, общая для входа и регистрации. */
export function AuthForm(props: Props) {
  const id = useId()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<FieldErrors>({})

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const credentials = { email: email.trim(), password }
    const found = validate(credentials, props.checkPasswordLength)
    setErrors(found)
    if (Object.keys(found).length === 0) props.onSubmit(credentials)
  }

  const emailError = errors.email
  const passwordError = errors.password

  return (
    <main className={styles.page}>
      <form className={styles.card} onSubmit={handleSubmit} noValidate aria-labelledby={`${id}-title`}>
        <h1 id={`${id}-title`} className={styles.title}>
          {props.title}
        </h1>

        {props.serverError && (
          <p className={styles.formError} role="alert">
            {props.serverError}
          </p>
        )}

        <div className={styles.field}>
          <label htmlFor={`${id}-email`}>Email</label>
          <input
            id={`${id}-email`}
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value)
            }}
            aria-invalid={emailError ? true : undefined}
            aria-describedby={emailError ? `${id}-email-error` : undefined}
            autoFocus
          />
          {emailError && (
            <span id={`${id}-email-error`} className={styles.fieldError}>
              {emailError}
            </span>
          )}
        </div>

        <div className={styles.field}>
          <label htmlFor={`${id}-password`}>Пароль</label>
          <input
            id={`${id}-password`}
            type="password"
            autoComplete={props.checkPasswordLength ? 'new-password' : 'current-password'}
            value={password}
            onChange={(event) => {
              setPassword(event.target.value)
            }}
            aria-invalid={passwordError ? true : undefined}
            aria-describedby={passwordError ? `${id}-password-error` : undefined}
          />
          {passwordError && (
            <span id={`${id}-password-error`} className={styles.fieldError}>
              {passwordError}
            </span>
          )}
        </div>

        <button className={styles.submit} type="submit" disabled={props.isPending}>
          {props.isPending ? props.pendingLabel : props.submitLabel}
        </button>

        <p className={styles.footer}>
          {props.footer.text} <Link to={props.footer.to}>{props.footer.linkLabel}</Link>
        </p>
      </form>
    </main>
  )
}
