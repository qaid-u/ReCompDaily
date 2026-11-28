import { PageTitle } from '../ui'
import ItemsForm from './ItemsForm'
import type { Draft } from './useDraft'

export default function AddMeal({
  draft,
}: {
  draft: Draft & { discard: () => void }
}) {
  return (
    <>
      <PageTitle icon="plus">Add meal</PageTitle>
      <p className="text-(--rc-text-muted)">
        Not saved yet. It is saved with the time you press Save.
      </p>
      <ItemsForm
        draft={draft}
        saveLabel="Save meal"
        onDiscard={draft.discard}
      />
    </>
  )
}
