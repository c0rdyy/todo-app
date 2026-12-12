import { reorderedIds } from './order'

describe('reorderedIds', () => {
  it('переносит задачу вниз', () => {
    expect(reorderedIds([1, 2, 3], 1, 3)).toEqual([2, 3, 1])
  })

  it('переносит задачу вверх', () => {
    expect(reorderedIds([1, 2, 3], 3, 1)).toEqual([3, 1, 2])
  })

  it('не меняет исходный массив', () => {
    const ids = [1, 2, 3]
    reorderedIds(ids, 1, 2)
    expect(ids).toEqual([1, 2, 3])
  })

  it('возвращает null, если задача осталась на месте или id неизвестен', () => {
    expect(reorderedIds([1, 2, 3], 2, 2)).toBeNull()
    expect(reorderedIds([1, 2, 3], 9, 2)).toBeNull()
  })
})
