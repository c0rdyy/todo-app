import styles from './App.module.css'

/** Корневой компонент. Маршруты и экраны появятся в следующих шагах. */
export function App() {
  return (
    <main className={styles.page}>
      <h1 className={styles.title}>Список задач</h1>
      <div className={styles.card}>Скоро здесь будут ваши задачи</div>
    </main>
  )
}
