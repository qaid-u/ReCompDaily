import { useCallback, useEffect, useState } from 'react'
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
import { LoadError, Loading, PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import type { DraftItem } from './draftMath'
import ItemsForm from './ItemsForm'
import RemoveMeal, { type Ask } from './RemoveMeal'
import { mealTime } from './summary'
import { filled, useItems } from './useDraft'

/**
 * Why a form must be kept while the owner is on other screens: a save or removal is
 * running, or one was not confirmed. `at` is the meal's time, to tell meals apart.
 */
export type Hold = {
  status: 'pending' | 'not-saved' | 'not-removed'
  at: string
}

type Props = {
  /** Must not change between renders. */
  onHold: (id: string, hold: Hold | null) => void
  onChanged: (id: string, what: 'updated' | 'removed') => void
  onDiscard: (id: string) => void
  /** The list the owner came from. */
  back: { href: string; label: string }
}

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
  back,
  ...props
}: Props & { id: string }) {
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
      <PageTitle icon="edit">Edit meal</PageTitle>
      <a href={back.href} className="inline-block min-h-11 py-2 underline">
        Back to {back.label}
      </a>
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' &&
        (state.data ? (
          <EditForm meal={state.data} {...props} />
        ) : (
          <p className="mt-2">This meal was removed or does not exist.</p>
        ))}
    </>
  )
}

function EditForm({
  meal,
  onHold,
  onChanged,
  onDiscard,
}: Omit<Props, 'back'> & { meal: Meal }) {
  const list = useItems(() => meal.items.map(toDraft))
  const [ask, setAsk] = useState<Ask | null>(null)
  const [removing, setRemoving] = useState(false)
  const [removeFailed, setRemoveFailed] = useState(false)

  const status: Hold['status'] | null =
    list.saving || removing
      ? 'pending'
      : removeFailed
        ? 'not-removed'
        : list.unsaved
          ? 'not-saved'
          : null
  useEffect(() => {
    onHold(meal.id, status && { status, at: mealTime(meal.logged_at) })
  }, [status, meal, onHold])

  // The whole list is sent, so sending it twice changes nothing more.
  const save = () =>
    list.save(
      async () => {
        await editMeal(
          meal.id,
          list.items.map((item) => ({ id: item.id, ...filled(item) })),
        )
        onChanged(meal.id, 'updated')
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
      onChanged(meal.id, 'removed')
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
        discards them, unless a save is running or has failed.
      </p>
      {/* Nothing can be changed or saved while the meal is being removed. */}
      <fieldset disabled={removing} className="min-w-0">
        <ItemsForm
          draft={{ ...list, save }}
          saveLabel="Save changes"
          onRemoveLast={() => setAsk({ why: 'last-item' })}
          onDiscard={() => onDiscard(meal.id)}
        />
      </fieldset>
      <RemoveMeal
        ask={ask}
        oneItem={list.items.length === 1}
        saving={list.saving}
        removing={removing}
        failed={removeFailed}
        onAsk={() => setAsk({ why: 'button' })}
        onKeep={() => {
          setAsk(null)
          setRemoveFailed(false)
        }}
        onRemove={() => void remove()}
      />
    </>
  )
}
