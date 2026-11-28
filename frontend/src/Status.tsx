// What the whole app shows: requests in progress, and a lost connection.
import { useSyncExternalStore } from 'react'
import { isBusy, watchBusy } from './api'
import { useOnline } from './online'

/** Decoration over the screens' own "Loading" and "Saving…" words. */
export function BusyBar() {
  const busy = useSyncExternalStore(watchBusy, isBusy)
  return busy ? <div className="busy-bar" aria-hidden="true" /> : null
}

export function OfflineBanner() {
  if (useOnline()) return null
  return (
    <p
      role="alert"
      className="mb-2 rounded-2xl border-2 border-(--rc-warning) p-3 font-bold text-(--rc-warning)"
    >
      <span aria-hidden="true">⚠ </span>
      You&rsquo;re offline. Nothing can be saved right now. What you have typed
      stays on this screen.
    </p>
  )
}
