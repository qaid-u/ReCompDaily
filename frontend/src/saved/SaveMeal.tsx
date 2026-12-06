// "Save as reusable meal" (FR-015): an explicit save of the items typed above under a name.
// It does not log the meal.
import { useState } from 'react'
import { ApiError, saveSavedFood, type Item } from '../api'
import Button from '../effects/Button'
import { IconText } from '../icons'
import { useOnline } from '../online'
import { ErrorText } from '../ui'

const FAILURE: Record<string, string> = {
  saved_food_name_taken:
    'A saved food already has this name, ignoring capitals and extra spaces. Choose another name.',
}

/** The backend's words, with the item number they belong to. */
function problems(error: unknown): string[] {
  if (!(error instanceof ApiError)) return ['Could not save. Try again.']
  if (FAILURE[error.code]) return [FAILURE[error.code]]
  if (error.errors.length === 0) return ['Could not save. Try again.']
  return error.errors.map(({ field, message }) => {
    const item = /^body\.items\.(\d+)\./.exec(field)?.[1]
    const text = message.replace(/^Value error, /, '')
    return item === undefined ? text : `Item ${Number(item) + 1}: ${text}`
  })
}

export default function SaveMeal({
  items,
  onSaved,
}: {
  /** What is typed above, as it would be sent. */
  items: () => Partial<Item>[]
  onSaved: () => void
}) {
  const online = useOnline()
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [errors, setErrors] = useState<string[]>([])
  const [done, setDone] = useState<string | null>(null)

  async function save() {
    if (busy) return
    setBusy(true)
    setErrors([])
    setDone(null)
    try {
      const saved = await saveSavedFood({ name, items: items() })
      setDone(saved.name)
      setName('')
      onSaved()
    } catch (error) {
      setErrors(problems(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section aria-labelledby="save-reusable" className="card mt-3 space-y-2">
      <h2 id="save-reusable" className="text-lg">
        <IconText icon="plus">Save as reusable meal</IconText>
      </h2>
      <label htmlFor="saved-name">Name</label>
      <input
        id="saved-name"
        className="field"
        autoComplete="off"
        maxLength={100}
        value={name}
        disabled={busy}
        onChange={(event) => setName(event.target.value)}
      />
      <Button disabled={busy || !online || !name.trim()} onClick={save}>
        <IconText icon="check">
          {busy ? 'Saving…' : 'Save as reusable meal'}
        </IconText>
      </Button>
      {done && (
        <p role="status">
          Saved as {done}. This did not log a meal: press Save meal for that.
        </p>
      )}
      {errors.length > 0 && (
        <div role="alert">
          {errors.map((message) => (
            <ErrorText key={message}>{message}</ErrorText>
          ))}
        </div>
      )}
    </section>
  )
}
