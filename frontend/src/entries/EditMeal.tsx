import { useCallback, useEffect, useRef } from 'react'
import {
  ApiError,
  VALUES,
  editMeal,
  getMeal,
  trimDecimal,
  type Meal,
  type SavedItem,
} from '../api'
import { LoadError, Loading } from '../ui'
import { useLoad } from '../useLoad'
import ItemsForm from './ItemsForm'
import { filled, useItems, type DraftItem } from './useDraft'

/** `move` says that the owner is still on this screen, so may be taken on. */
export type OnChanged = (move: boolean) => void

const isGone = (error: unknown) =>
  error instanceof ApiError && error.code === 'meal_not_found'

function toDraft(item: SavedItem): DraftItem {
  const draft = { ...item, quantity: trimDecimal(item.quantity) }
  for (const value of VALUES) draft[value] = trimDecimal(item[value])
  return draft
}

export default function EditMeal({
  id,
  onSaved,
}: {
  id: string
  onSaved: OnChanged
}) {
  // A removed entry is an answer, not a failure to load.
  const load = useCallback(
    () =>
      getMeal(id).catch((error: unknown) => {
        if (isGone(error)) return null
        throw error
      }),
    [id],
  )
  const { state, reload } = useLoad(load)

  return (
    <>
      <h1 className="text-2xl font-bold">Edit meal</h1>
      <a href="#today" className="inline-block min-h-11 py-2 underline">
        Back to Today
      </a>
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' &&
        (state.data ? (
          <EditForm meal={state.data} onSaved={onSaved} />
        ) : (
          <p className="mt-2">This meal was removed or does not exist.</p>
        ))}
    </>
  )
}

function EditForm({ meal, onSaved }: { meal: Meal; onSaved: OnChanged }) {
  const list = useItems(() => meal.items.map(toDraft))
  const here = useRef(false)
  useEffect(() => {
    here.current = true
    return () => {
      here.current = false
    }
  }, [])

  // The whole list is sent, so sending it twice changes nothing more.
  const save = () =>
    list.save(
      async () => {
        await editMeal(
          meal.id,
          list.items.map((item) => ({ id: item.id, ...filled(item) })),
        )
        onSaved(here.current)
      },
      (error) =>
        isGone(error)
          ? 'This meal was removed, so your changes were not saved.'
          : 'Could not confirm the save. Your input is kept. Press Save changes to try again; sending it twice is safe.',
    )

  return (
    <>
      <p className="text-(--rc-text-muted)">
        Changes are not saved until you press Save changes. Leaving this screen
        discards them.
      </p>
      <ItemsForm draft={{ ...list, save }} saveLabel="Save changes" />
    </>
  )
}
