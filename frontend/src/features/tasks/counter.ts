import { pluralize } from '../../lib/plural'

/** «Осталась 1 задача», «Осталось 3 задачи», «Осталось 5 задач». */
export function formatRemaining(count: number): string {
  const verb = pluralize(count, ['Осталась', 'Осталось', 'Осталось'])
  const noun = pluralize(count, ['задача', 'задачи', 'задач'])
  return `${verb} ${String(count)} ${noun}`
}
