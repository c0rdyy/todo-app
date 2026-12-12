import type { Task } from '../../api'
import { applyFilter, parseFilter } from './filters'

function task(id: number, isCompleted: boolean): Task {
  return {
    id,
    title: `Задача ${String(id)}`,
    is_completed: isCompleted,
    position: id,
    created_at: '2026-12-12T13:00:00Z',
    updated_at: '2026-12-12T13:00:00Z',
  }
}

const tasks = [task(1, false), task(2, true), task(3, false)]

describe('parseFilter', () => {
  it.each([
    ['active', 'active'],
    ['completed', 'completed'],
    ['all', 'all'],
    [null, 'all'],
    ['ACTIVE', 'all'],
    ['что-то', 'all'],
  ] as const)('%s → %s', (value, expected) => {
    expect(parseFilter(value)).toBe(expected)
  })
})

describe('applyFilter', () => {
  it('оставляет активные задачи', () => {
    expect(applyFilter(tasks, 'active').map((item) => item.id)).toEqual([1, 3])
  })

  it('оставляет выполненные задачи', () => {
    expect(applyFilter(tasks, 'completed').map((item) => item.id)).toEqual([2])
  })

  it('для «все» возвращает копию списка в том же порядке', () => {
    const result = applyFilter(tasks, 'all')
    expect(result).toEqual(tasks)
    expect(result).not.toBe(tasks)
  })
})
