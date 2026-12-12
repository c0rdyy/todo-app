import { formatRemaining } from './counter'

describe('formatRemaining', () => {
  it.each([
    [1, 'Осталась 1 задача'],
    [3, 'Осталось 3 задачи'],
    [5, 'Осталось 5 задач'],
    [11, 'Осталось 11 задач'],
    [21, 'Осталась 21 задача'],
  ])('%i → %s', (count, expected) => {
    expect(formatRemaining(count)).toBe(expected)
  })
})
