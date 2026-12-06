// A draft from a description (FR-009). Nothing is saved: the items go into the form below,
// where they are edited and saved like any typed meal.
import { useRef, useState } from 'react'
import {
  ApiError,
  estimateMeal,
  estimatePhoto,
  nameKey,
  type Item,
  type SavedFood,
} from '../api'
import Button from '../effects/Button'
import { IconText } from '../icons'
import { useOnline } from '../online'
import { summary } from './summary'
import { ErrorText } from '../ui'
import AiUsageMeter from './AiUsageMeter'
import { shrinkPhoto } from './photo'

type Draftable = Item & { flagged?: boolean }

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
  saved,
  onUse,
}: {
  /** Something is already typed below. */
  dirty: boolean
  /** Saved foods, for the exact-name match that needs no AI call. */
  saved: SavedFood[]
  onUse: (items: Draftable[]) => void
}) {
  const online = useOnline()
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [calls, setCalls] = useState(0)
  const [error, setError] = useState<string | null>(null)
  // An estimate that waits for the owner to agree that it replaces what they typed.
  const [pending, setPending] = useState<Draftable[] | null>(null)

  // A saved food named like the text: offered instead of an estimate (FR-015).
  const [offer, setOffer] = useState<SavedFood | null>(null)

  const picker = useRef<HTMLInputElement>(null)

  function choose(items: Draftable[]) {
    if (dirty) setPending(items)
    else onUse(items)
  }

  async function estimate() {
    if (busy || !text.trim()) return
    const match = saved.find((food) => food.name_key === nameKey(text))
    if (match) {
      setError(null)
      setPending(null)
      setOffer(match)
      return
    }
    setOffer(null)
    await run(() => estimateMeal(text.trim()))
  }

  async function estimateFrom(file: File | undefined) {
    if (busy || !file) return
    await run(async () => estimatePhoto(await shrinkPhoto(file)))
  }

  async function run(ask: () => Promise<{ items: Draftable[] }>) {
    setBusy(true)
    setError(null)
    setPending(null)
    try {
      choose((await ask()).items)
    } catch (failure) {
      const code = failure instanceof ApiError ? failure.code : ''
      // A failed estimate is never retried by itself.
      setError(
        FAILURE[code] ??
          'Could not make an estimate. Enter the meal by hand below.',
      )
    } finally {
      setBusy(false)
      setCalls((n) => n + 1)
    }
  }

  return (
    <section aria-labelledby="estimate-meal" className="card mt-3 space-y-2">
      <h2 id="estimate-meal" className="text-lg">
        Describe or photograph it
      </h2>
      <label htmlFor="estimate-text">What did you eat?</label>
      <textarea
        id="estimate-text"
        className="field"
        rows={3}
        placeholder="For example: 2 eggs and a slice of toast"
        maxLength={MAX_TEXT}
        value={text}
        disabled={busy}
        onChange={(event) => setText(event.target.value)}
      />
      <p className="text-sm text-(--rc-text-muted)">
        An AI guess that you check and edit below. Sent to Google&apos;s free
        Gemini service, which may use it to improve its products: fake or
        non-sensitive meals only, no faces or documents in photos.
      </p>
      <Button
        variant="primary"
        disabled={busy || !online || !text.trim()}
        onClick={estimate}
      >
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
        <IconText icon="plus">Or estimate from a photo</IconText>
      </Button>
      <AiUsageMeter key={calls} />
      {error && (
        <div role="alert">
          <ErrorText>{error}</ErrorText>
        </div>
      )}
      {offer && (
        <div role="group" aria-label="Saved food found" className="space-y-2">
          <p className="font-extrabold">
            You have a saved food named {offer.name}: {summary(offer.totals)}.
            No estimate was made.
          </p>
          <Button
            onClick={() => {
              choose(offer.items)
              setOffer(null)
            }}
          >
            <IconText icon="check">Use saved food</IconText>
          </Button>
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
