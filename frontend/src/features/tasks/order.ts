import { arrayMove } from '@dnd-kit/sortable'

/** Вычислить новый порядок id после перетаскивания или `null`, если он не изменился. */
export function reorderedIds(ids: readonly number[], activeId: number, overId: number) {
  const from = ids.indexOf(activeId)
  const to = ids.indexOf(overId)
  if (from === -1 || to === -1 || from === to) return null
  return arrayMove([...ids], from, to)
}
