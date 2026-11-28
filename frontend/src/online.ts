// Whether the phone says it has a connection (FR-020). Saving waits for one, and
// nothing is queued or retried by itself.
import { useSyncExternalStore } from 'react'

function watch(changed: () => void) {
  window.addEventListener('online', changed)
  window.addEventListener('offline', changed)
  return () => {
    window.removeEventListener('online', changed)
    window.removeEventListener('offline', changed)
  }
}

export const useOnline = () =>
  useSyncExternalStore(watch, () => navigator.onLine)
