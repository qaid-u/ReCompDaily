import type { EstimatedItem, Meal } from '../api'
import { PageTitle } from '../ui'
import EstimateMeal from './EstimateMeal'
import ItemsForm from './ItemsForm'
import RecentMeals from './RecentMeals'
import type { Draft } from './useDraft'

export default function AddMeal({
  draft,
  onRepeat,
}: {
  draft: Draft & {
    discard: () => void
    dirty: boolean
    fill: (items: EstimatedItem[]) => void
  }
  onRepeat: (meal: Meal) => void
}) {
  return (
    <>
      <PageTitle icon="plus">Add meal</PageTitle>
      <p className="text-sm text-(--rc-text-muted)">
        Not saved yet. It is saved with the time you press Save.
      </p>
      {!draft.saving && !draft.unsaved && <RecentMeals onPick={onRepeat} />}
      {!draft.saving && !draft.unsaved && (
        <EstimateMeal dirty={draft.dirty} onUse={draft.fill} />
      )}
      <ItemsForm
        draft={draft}
        saveLabel="Save meal"
        onDiscard={draft.discard}
      />
    </>
  )
}
