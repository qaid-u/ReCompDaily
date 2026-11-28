// Removing asks first: the app has no way to bring a meal back.
import { IconText } from '../icons'
import { useEffect, useId, useRef } from 'react'
import Button, { type ButtonElement } from '../effects/Button'
import { useOnline } from '../online'
import { ErrorText } from '../ui'

/**
 * `last-item`: the owner tried to remove the only item left. Each press makes a new
 * object, so that asking again returns focus to the question.
 */
export type Ask = { why: 'button' | 'last-item' }

export default function RemoveMeal({
  ask,
  oneItem,
  saving,
  removing,
  failed,
  onAsk,
  onKeep,
  onRemove,
}: {
  ask: Ask | null
  oneItem: boolean
  saving: boolean
  removing: boolean
  failed: boolean
  onAsk: () => void
  onKeep: () => void
  onRemove: () => void
}) {
  const question = useRef<HTMLDivElement>(null)
  const opener = useRef<ButtonElement>(null)
  const online = useOnline()
  const asked = useRef(false)
  // More than one meal's form can be on the page, all but one hidden.
  const heading = useId()

  // Focus follows the question as it opens, and returns when it closes.
  useEffect(() => {
    if (ask) question.current?.focus()
    else if (asked.current) opener.current?.focus()
    asked.current = ask !== null
  }, [ask, failed])

  if (!ask) {
    return (
      <div className="mt-8">
        <Button ref={opener} disabled={saving} onClick={onAsk}>
          <IconText icon="trash">Remove meal</IconText>
        </Button>
      </div>
    )
  }
  return (
    <div
      ref={question}
      role="group"
      aria-labelledby={heading}
      tabIndex={-1}
      className="card mt-8 space-y-3 border-(--rc-danger)!"
    >
      {ask.why === 'last-item' && oneItem && (
        <p>A meal needs at least one item. You can remove the whole meal.</p>
      )}
      <p id={heading} className="font-semibold">
        Remove this meal?
      </p>
      <p>
        It leaves Today and its totals. The record is kept, but the app cannot
        bring it back.
      </p>
      {failed && (
        <div role="alert">
          <ErrorText>
            Could not confirm the removal. Try again; removing it twice is
            harmless.
          </ErrorText>
        </div>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className="button button-danger"
          disabled={saving || removing || !online}
          onClick={onRemove}
        >
          <IconText icon="trash">
            {removing ? 'Removing…' : 'Yes, remove meal'}
          </IconText>
        </button>
        <Button disabled={removing} onClick={onKeep}>
          <IconText icon="close">Keep meal</IconText>
        </Button>
      </div>
    </div>
  )
}
