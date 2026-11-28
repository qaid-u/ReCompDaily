import ItemsForm from './ItemsForm'
import type { Draft } from './useDraft'

export default function AddMeal({
  draft,
}: {
  draft: Draft & { discard: () => void }
}) {
  return (
    <>
      <h1 className="text-2xl font-bold">Add meal</h1>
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
