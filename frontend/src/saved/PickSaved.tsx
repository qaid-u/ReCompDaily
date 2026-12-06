// Saved foods (FR-015): a name-ordered list with search. Picking one copies its items into
// the new-meal draft; nothing is logged until Save, and no AI is called.
import { useState } from 'react'
import { nameKey, type SavedFood } from '../api'
import Button from '../effects/Button'
import { IconText } from '../icons'
import { summary } from '../entries/summary'

export default function PickSaved({
  foods,
  dirty,
  onUse,
}: {
  foods: SavedFood[]
  /** Something is already typed in the new meal. */
  dirty: boolean
  onUse: (food: SavedFood) => void
}) {
  const [query, setQuery] = useState('')
  // A food waiting for the owner to agree that it replaces what they typed.
  const [pending, setPending] = useState<SavedFood | null>(null)
  if (foods.length === 0) {
    return (
      <p className="card mt-3 text-(--rc-text-muted)">
        No saved foods yet. After adding a meal, use &quot;Save this as a
        reusable meal&quot; to find it here next time.
      </p>
    )
  }
  const key = nameKey(query)
  const shown = foods.filter((food) => food.name_key.includes(key))

  return (
    <section aria-labelledby="saved-foods" className="card mt-3 space-y-2">
      <h2 id="saved-foods" className="text-lg">
        <IconText icon="repeat">Saved foods</IconText>
      </h2>
      <label htmlFor="saved-search">Search saved foods</label>
      <input
        id="saved-search"
        type="search"
        className="field"
        autoComplete="off"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      {shown.length === 0 && <p>No saved food has that in its name.</p>}
      <ul className="space-y-2">
        {shown.map((food) => (
          <li key={food.id} className="space-y-1">
            <p className="font-extrabold break-words">{food.name}</p>
            <p className="text-sm text-(--rc-text-muted)">
              {food.items.length} item{food.items.length === 1 ? '' : 's'} ·{' '}
              {summary(food.totals)}
            </p>
            <Button onClick={() => (dirty ? setPending(food) : onUse(food))}>
              <IconText icon="check">
                Use saved food<span className="sr-only">: {food.name}</span>
              </IconText>
            </Button>
          </li>
        ))}
      </ul>
      {pending && (
        <div
          role="group"
          aria-label="Replace the typed meal?"
          className="space-y-2"
        >
          <p className="font-extrabold">
            Replace the new meal you started with {pending.name}?
          </p>
          <Button
            onClick={() => {
              onUse(pending)
              setPending(null)
            }}
          >
            <IconText icon="repeat">Replace it</IconText>
          </Button>
          <Button onClick={() => setPending(null)}>
            <IconText icon="close">Keep what I typed</IconText>
          </Button>
        </div>
      )}
    </section>
  )
}
