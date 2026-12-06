// A draft from a description (FR-009). Nothing is saved: the items go into the form below,
// where they are edited and saved like any typed meal.
import { useRef, useState } from 'react'
import {
  ApiError,
  estimateMeal,
  estimatePhoto,
  type EstimatedItem,
} from '../api'
import Button from '../effects/Button'
import { IconText } from '../icons'
import { useOnline } from '../online'
import { ErrorText } from '../ui'
import { shrinkPhoto } from './photo'

const MAX_TEXT = 500

const FAILURE: Record<string, string> = {
  ai_disabled: 'Estimates are turned off. Enter the meal by hand below.',
  ai_cap_reached:
    "Today's estimates are used up. They reset at midnight, Malaysia time. Enter the meal by hand below.",
  estimate_timeout:
    'The estimate took too long. What you typed is kept. Enter the meal by hand below.',
  photo_invalid:
    'That photo could not be used. Try another, or enter the meal by hand below.',
  photo_too_large:
    'That photo is too large. Try another, or enter the meal by hand below.',
  unreachable: 'Could not reach the app. Enter the meal by hand below.',
}

export default function EstimateMeal({
  dirty,
  onUse,
}: {
  /** Something is already typed below. */
  dirty: boolean
  onUse: (items: EstimatedItem[]) => void
}) {
  const online = useOnline()
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // An estimate that waits for the owner to agree that it replaces what they typed.
  const [pending, setPending] = useState<EstimatedItem[] | null>(null)

  const picker = useRef<HTMLInputElement>(null)

  async function estimate() {
    if (busy || !text.trim()) return
    await run(() => estimateMeal(text.trim()))
  }

  async function estimateFrom(file: File | undefined) {
    if (busy || !file) return
    await run(async () => estimatePhoto(await shrinkPhoto(file)))
  }

  async function run(ask: () => Promise<{ items: EstimatedItem[] }>) {
    setBusy(true)
    setError(null)
    setPending(null)
    try {
      const { items } = await ask()
      if (dirty) setPending(items)
      else onUse(items)
    } catch (failure) {
      const code = failure instanceof ApiError ? failure.code : ''
      // A failed estimate is never retried by itself.
      setError(
        FAILURE[code] ??
          'Could not make an estimate. Enter the meal by hand below.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <section aria-labelledby="estimate-meal" className="card mt-3 space-y-2">
      <h2 id="estimate-meal" className="text-lg">
        <IconText icon="plus">Describe it instead</IconText>
      </h2>
      <label htmlFor="estimate-text">What did you eat?</label>
      <textarea
        id="estimate-text"
        className="field"
        rows={2}
        maxLength={MAX_TEXT}
        value={text}
        disabled={busy}
        onChange={(event) => setText(event.target.value)}
      />
      <p className="text-sm text-(--rc-text-muted)">
        An AI guess to check and edit. Your words or photo are sent to
        Google&apos;s free Gemini service, which may use them to improve its
        products, so use fake or non-sensitive meals only, with no faces,
        documents or screens in a photo.
      </p>
      <Button disabled={busy || !online || !text.trim()} onClick={estimate}>
        <IconText icon="check">{busy ? 'Estimating…' : 'Estimate'}</IconText>
      </Button>
      <input
        ref={picker}
        type="file"
        accept="image/*"
        aria-label="Meal photo"
        hidden
        onChange={(event) => {
          const file = event.target.files?.[0]
          event.target.value = '' // the photo is not kept in the page
          void estimateFrom(file)
        }}
      />
      <Button
        disabled={busy || !online}
        onClick={() => picker.current?.click()}
      >
        <IconText icon="plus">Estimate from a photo</IconText>
      </Button>
      {error && (
        <div role="alert">
          <ErrorText>{error}</ErrorText>
        </div>
      )}
      {pending && (
        <div
          role="group"
          aria-label="Replace the typed meal?"
          className="space-y-2"
        >
          <p className="font-extrabold">
            Replace the new meal you started with this estimate?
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
