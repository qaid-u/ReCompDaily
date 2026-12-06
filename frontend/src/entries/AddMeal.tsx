import { getSavedFoods, type Item, type Meal } from '../api'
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
  return (
    <>
      <PageTitle icon="plus">Add meal</PageTitle>
      <p className="text-sm text-(--rc-text-muted)">
        {day
          ? `Not saved yet. It is saved on ${formatDate(day)}, at 12:00.`
          : 'Not saved yet. It is saved with the time you press Save.'}
      </p>
      {!draft.saving && !draft.unsaved && <RecentMeals onPick={onRepeat} />}
      {free && (
        <PickSaved
          foods={saved}
          dirty={draft.dirty}
          onUse={(food) => draft.fill(food.items)}
        />
      )}
      {free && (
        <EstimateMeal dirty={draft.dirty} saved={saved} onUse={draft.fill} />
      )}
      <ItemsForm
        draft={draft}
        saveLabel="Save meal"
        onDiscard={draft.discard}
      />
      <SaveMeal items={() => draft.items.map(filled)} onSaved={reload} />
    </>
  )
}
