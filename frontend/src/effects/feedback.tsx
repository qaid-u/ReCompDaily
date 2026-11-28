// Feedback controls: text field, rating, help hint, toast and loading bar. Each
// has a native twin for when animations are off.
import { useEffect, useRef } from 'react'
import { useElementEvent, useElementValue } from './elements'
import { useSakuga } from './loader'

type Valued = HTMLElement & { value: string }

/**
 * Text only: the Sakuga field has no decimal keypad or read-only state, so number
 * fields stay native. It is disabled while saving instead.
 */
export function TextField({
  id,
  label,
  value,
  disabled,
  invalid,
  onChange,
}: {
  id: string
  label: string
  value: string
  disabled?: boolean
  invalid?: boolean
  onChange: (value: string) => void
}) {
  const sakuga = useSakuga('input')
  const ref = useRef<Valued>(null)
  useElementEvent(ref, 'input', (el) => onChange(el.value), sakuga)
  // Its inner field is outside the form, so Enter has to be passed on.
  useElementEvent(
    ref,
    'keydown',
    (el, event) => {
      if ((event as KeyboardEvent).key !== 'Enter') return
      event.preventDefault()
      el.closest('form')?.requestSubmit()
    },
    sakuga,
  )
  useElementValue(ref, 'value', value)

  if (sakuga) {
    return (
      <sakuga-input
        ref={ref}
        id={id}
        class="sk-wide mb-2 block"
        label={label}
        value={value}
        disabled={disabled}
        aria-invalid={invalid ? true : undefined}
      />
    )
  }
  return (
    <input
      id={id}
      className="field"
      autoComplete="off"
      readOnly={disabled}
      value={value}
      aria-invalid={invalid ? true : undefined}
      aria-describedby={invalid ? `${id}-error` : undefined}
      onChange={(event) => onChange(event.target.value)}
    />
  )
}

/** 0 means not rated. Pressing the lit star again clears it. */
export function Rating({
  label,
  value,
  disabled,
  onChange,
}: {
  label: string
  value: number
  disabled?: boolean
  onChange: (value: number) => void
}) {
  const sakuga = useSakuga('rating')
  const ref = useRef<HTMLElement & { value: number }>(null)
  useElementEvent(ref, 'change', (el) => onChange(el.value), sakuga)
  useElementValue(ref, 'value', value)

  if (sakuga) {
    return <sakuga-rating ref={ref} label={label} disabled={disabled} />
  }
  return (
    <select
      aria-label={label}
      className="field"
      value={value}
      onChange={(event) => {
        if (!disabled) onChange(Number(event.target.value))
      }}
    >
      <option value={0}>Not rated</option>
      {[1, 2, 3, 4, 5].map((stars) => (
        <option key={stars} value={stars}>
          {stars} of 5 stars
        </option>
      ))}
    </select>
  )
}

/**
 * A short hint next to the thing it explains. Without animations it is simply
 * shown, so `text` must make sense on its own.
 */
export function Help({ label, text }: { label: string; text: string }) {
  if (useSakuga('tooltip')) {
    return <sakuga-tooltip label={label} text={text} />
  }
  return <p className="text-sm text-(--rc-text-muted)">{text}</p>
}

export type Message = { text: string; at: number }

/** Success messages only. Failures stay on screen beside what failed. */
export function Toaster({ message }: { message: Message | null }) {
  const sakuga = useSakuga('toast')
  const ref = useRef<
    HTMLElement & { show: (text: string) => void; hide: () => void }
  >(null)
  useEffect(() => {
    if (sakuga && message) ref.current?.show(message.text)
  }, [sakuga, message])

  if (sakuga) return <sakuga-toast ref={ref} class="app-toast" />
  return (
    <p role="status" className="font-extrabold text-(--rc-success)">
      {message && `✓ ${message.text}`}
    </p>
  )
}

/**
 * `progress` runs from 0 to 1 with a real task. `onDone` is called once the bar
 * has reached the end, a moment after the task has.
 */
export function LoadingBar({
  label,
  progress,
  onDone,
}: {
  label: string
  progress: number
  onDone: () => void
}) {
  const sakuga = useSakuga('progress')
  const ref = useRef<HTMLElement & { set: (n: number) => void }>(null)
  useElementEvent(ref, 'sakuga:done', () => onDone(), sakuga)
  useEffect(() => {
    if (sakuga) ref.current?.set(progress)
  }, [sakuga, progress])

  // Never leave the owner waiting: a hidden page draws no frames.
  const finish = useRef(onDone)
  useEffect(() => {
    finish.current = onDone
  })
  const complete = progress >= 1
  useEffect(() => {
    if (!complete) return
    const timer = setTimeout(() => finish.current(), sakuga ? 4000 : 0)
    return () => clearTimeout(timer)
  }, [complete, sakuga])

  if (sakuga) {
    return <sakuga-progress ref={ref} class="mx-auto" label={label} />
  }
  return (
    <progress
      aria-label={label}
      className="h-4 w-full accent-(--rc-primary)"
      max={1}
      value={progress}
    />
  )
}
