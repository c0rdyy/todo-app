import styles from './FullPageMessage.module.css'

interface Props {
  children: React.ReactNode
}

/** Сообщение по центру экрана: загрузка сессии или ошибка связи. */
export function FullPageMessage({ children }: Props) {
  return (
    <div className={styles.wrapper} role="status">
      {children}
    </div>
  )
}
