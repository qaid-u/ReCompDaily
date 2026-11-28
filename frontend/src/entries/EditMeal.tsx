import { useCallback, useEffect, useRef, useState } from 'react'
import {
  ApiError,
  VALUES,
  editMeal,
  getMeal,
  removeMeal,
  trimDecimal,
  type Meal,
  type SavedItem,
} from '../api'
import { LoadError, Loading } from '../ui'
import { useLoad } from '../useLoad'
import type { DraftItem } from './draftMath'
import ItemsForm from './ItemsForm'
import RemoveMeal, { type Ask } from './RemoveMeal'
import { filled, useItems } from './useDraft'

/** `move` says that the owner is still on this screen, so may be taken on. */
export type OnChanged = (what: 'updated' | 'removed', move: boolean) => void

const isGone = (error: unknown) =>
  error instanceof ApiError && error.code === 'meal_not_found'

function toDraft(item: SavedItem): DraftItem {
  const loaded = { ...item, quantity: trimDecimal(item.quantity) }
  for (const value of VALUES) loaded[value] = trimDecimal(item[value])
  // Its values scale from what was loaded, not from each keystroke.
  return { ...loaded, loaded }
}

export default function EditMeal({
  id,
  onChanged,
}: {
  id: string
  onChanged: OnChanged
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
          <EditForm meal={state.data} onChanged={onChanged} />
        ) : (
          <p className="mt-2">This meal was removed or does not exist.</p>
        ))}
    </>
  )
}

function EditForm({ meal, onChanged }: { meal: Meal; onChanged: OnChanged }) {
  const list = useItems(() => meal.items.map(toDraft))
  const [ask, setAsk] = useState<Ask | null>(null)
  const [removing, setRemoving] = useState(false)
  const [removeFailed, setRemoveFailed] = useState(false)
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
        onChanged('updated', here.current)
      },
      (error) =>
        isGone(error)
          ? 'This meal was removed, so your changes were not saved.'
          : 'Could not confirm the save. Your input is kept. Press Save changes to try again; sending it twice is safe.',
    )

  async function remove() {
    setRemoving(true)
    setRemoveFailed(false)
    try {
      await removeMeal(meal.id)
      onChanged('removed', here.current)
    } catch {
      setRemoveFailed(true)
    } finally {
      setRemoving(false)
    }
  }

  return (
    <>
      <p className="text-(--rc-text-muted)">
        Changes are not saved until you press Save changes. Leaving this screen
        discards them.
      </p>
      {/* Nothing can be changed or saved while the meal is being removed. */}
      <fieldset disabled={removing} className="min-w-0">
        <ItemsForm
          draft={{ ...list, save }}
          saveLabel="Save changes"
          onRemoveLast={() => setAsk('last-item')}
        />
      </fieldset>
      <RemoveMeal
        ask={ask}
        oneItem={list.items.length === 1}
        saving={list.saving}
        removing={removing}
        failed={removeFailed}
        onAsk={() => setAsk('button')}
        onKeep={() => {
          setAsk(null)
          setRemoveFailed(false)
        }}
        onRemove={() => void remove()}
      />
    </>
  )
}
