import { useState } from 'react'
import { getSavedFoods, type Item, type Meal } from '../api'
import { Tabs } from '../effects/choices'
import PickSaved from '../saved/PickSaved'
import SaveMeal from '../saved/SaveMeal'
import { formatDate } from '../targets/dates'
import { PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import EstimateMeal from './EstimateMeal'
import ItemsForm from './ItemsForm'
import RecentMeals from './RecentMeals'
import { filled, type Draft } from './useDraft'

export default function AddMeal({
  draft,
  day,
  onRepeat,
}: {
  draft: Draft & {
    discard: () => void
    dirty: boolean
    fill: (items: (Item & { flagged?: boolean })[]) => void
  }
  /** A past date to add to. Without one, the meal is for today. */
  day?: string
  onRepeat: (meal: Meal) => void
}) {
  // A shortcut only: if the list cannot load, estimating and typing work as before.
  const { state, reload } = useLoad(getSavedFoods)
  const saved = state.status === 'ready' ? state.data : []
  const free = !draft.saving && !draft.unsaved
  // Panels are hidden with a class, not unmounted, so typed text and searches survive a tab change.
  const [tab, setTab] = useState(0)
  const [reusable, setReusable] = useState(false)
  const panel = (index: number) => (tab === index ? '' : 'hidden')
  return (
    <>
      <PageTitle icon="plus">Add meal</PageTitle>
      <p className="text-sm text-(--rc-text-muted)">
        {day
          ? `Not saved yet. It is saved on ${formatDate(day)}, at 12:00.`
          : 'Not saved yet. It is saved with the time you press Save.'}
      </p>
      {free && (
        <section aria-labelledby="start-from">
          <h2 id="start-from" className="mt-4 text-lg">
            <span className="step">1</span> Start from
          </h2>
          <Tabs
            label="Start from"
            options={[
              ['describe', 'Describe'],
              ['saved', 'Saved'],
              ['recent', 'Recent'],
            ]}
            selected={tab}
            onChange={setTab}
          />
          <div className={panel(0)}>
            <EstimateMeal
              dirty={draft.dirty}
              saved={saved}
              onUse={draft.fill}
            />
          </div>
          <div className={panel(1)}>
            <PickSaved
              foods={saved}
              dirty={draft.dirty}
              onUse={(food) => draft.fill(food.items)}
            />
          </div>
          <div className={panel(2)}>
            <RecentMeals onPick={onRepeat} />
          </div>
          <p className="mt-2 text-sm text-(--rc-text-muted)">
            Or skip this and type the meal in below.
          </p>
        </section>
      )}
      <h2 className="mt-5 text-lg">
        <span className="step">{free ? 2 : 1}</span> Check and save
      </h2>
      <ItemsForm
        draft={draft}
        saveLabel="Save meal"
        onDiscard={draft.discard}
      />
      <button
        type="button"
        className="mt-3 min-h-11 cursor-pointer font-bold underline"
        aria-expanded={reusable}
        onClick={() => setReusable(!reusable)}
      >
        Save this as a reusable meal
      </button>
      {reusable && (
        <SaveMeal items={() => draft.items.map(filled)} onSaved={reload} />
      )}
    </>
  )
}
