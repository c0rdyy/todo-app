import { pluralize } from './plural'

const forms = ['задача', 'задачи', 'задач'] as const

describe('pluralize', () => {
  it.each([
    [1, 'задача'],
    [21, 'задача'],
    [101, 'задача'],
    [2, 'задачи'],
    [4, 'задачи'],
    [22, 'задачи'],
    [0, 'задач'],
    [5, 'задач'],
    [11, 'задач'],
    [12, 'задач'],
    [14, 'задач'],
    [25, 'задач'],
    [111, 'задач'],
  ])('%i → %s', (count, expected) => {
    expect(pluralize(count, forms)).toBe(expected)
  })
})
