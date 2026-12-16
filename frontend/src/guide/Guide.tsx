// The tutorial: shown on the first visit, and again from Settings.
import { useEffect, useRef, useState } from 'react'
import Icon, { type IconName } from '../icons'
import { GUIDE_EVENT } from './open'

const KEY = 'rc-guide'

const STEPS: [icon: IconName, title: string, text: string][] = [
  [
    'target',
    'Set your targets',
    'In Settings, enter your details to get daily calories and macros. On Today, mark the day as gym or rest.',
  ],
  [
    'plus',
    'Add a meal',
    'Press Add. Start from a description or photo, a saved food or a recent meal, or type it in. Check the numbers, then press Save meal.',
  ],
  [
    'today',
    'Follow your day',
    'Today shows what you have eaten against the target, with your streak and badges.',
  ],
  [
    'history',
    'Look back',
    'History shows past days and a month view. Weight keeps one reading a day and its 7-day average.',
  ],
  [
    'settings',
    'Keep a copy',
    'Settings, then My data, downloads your records. You can open this guide again under App.',
  ],
]

/** Storage can be blocked; the guide then shows again next time. */
function seen() {
  try {
    return localStorage.getItem(KEY) === 'seen'
  } catch {
    return false
  }
}

export default function Guide() {
  const dialog = useRef<HTMLDialogElement>(null)
  const [step, setStep] = useState(0)

  useEffect(() => {
    const open = () => {
      setStep(0)
      // Optional: a browser without modal dialogs gets no tutorial, not a crash.
      if (!dialog.current?.open) dialog.current?.showModal?.()
    }
    window.addEventListener(GUIDE_EVENT, open)
    if (!seen()) open()
    return () => window.removeEventListener(GUIDE_EVENT, open)
  }, [])

  function remember() {
    try {
      localStorage.setItem(KEY, 'seen')
    } catch {
      // Blocked storage is not fatal.
    }
  }

  const [icon, title, text] = STEPS[step]
  const last = step === STEPS.length - 1

  return (
    <dialog
      ref={dialog}
      // Esc and both closing buttons end up here.
      onClose={remember}
      aria-labelledby="guide-title"
      className="m-auto w-[calc(100%-2rem)] max-w-sm rounded-[20px] border-3 border-(--rc-border) bg-(--rc-surface) p-5 text-(--rc-text) backdrop:bg-(--rc-primary)/60"
    >
      <p className="text-sm font-bold text-(--rc-text-muted)">
        Step {step + 1} of {STEPS.length}
      </p>
      <div className="mt-2" aria-live="polite">
        <h2 id="guide-title" className="flex items-center gap-2 text-xl">
          <span className="grid size-10 shrink-0 place-items-center rounded-xl border-2 border-(--rc-border) bg-(--rc-accent)">
            <Icon name={icon} />
          </span>
          {title}
        </h2>
        <p className="mt-3 min-h-24">{text}</p>
      </div>
      <div className="mt-3 flex gap-3">
        {step > 0 && (
          <button
            type="button"
            className="button flex-1"
            onClick={() => setStep(step - 1)}
          >
            Back
          </button>
        )}
        <button
          type="button"
          className="button button-primary flex-1"
          onClick={() => (last ? dialog.current?.close() : setStep(step + 1))}
        >
          {last ? 'Start' : 'Next'}
        </button>
      </div>
      {!last && (
        <button
          type="button"
          className="mt-3 min-h-11 w-full cursor-pointer underline"
          onClick={() => dialog.current?.close()}
        >
          Skip tutorial
        </button>
      )}
    </dialog>
  )
}
