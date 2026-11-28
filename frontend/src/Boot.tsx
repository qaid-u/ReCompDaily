// Opening the app: the Sakuga files are loaded first, behind a loading bar that
// follows them, so that no control changes shape later. With animations off, or if
// loading fails, the app opens with plain controls.
import { useEffect, useState } from 'react'
import { LoadingBar } from './effects/feedback'
import {
  animationsOn,
  loadControl,
  loadControls,
  reducedMotion,
} from './effects/loader'

// The bar is for opening the app, not for every reload of the same visit.
const OPENED = 'recomp-opened'

function openedBefore() {
  try {
    return sessionStorage.getItem(OPENED) === 'yes'
  } catch {
    return false
  }
}

export default function Boot({ children }: { children: React.ReactNode }) {
  const [ready, setReady] = useState(() => !animationsOn())
  const [progress, setProgress] = useState(0)
  const [quiet] = useState(openedBefore)

  useEffect(() => {
    if (!ready) return
    try {
      sessionStorage.setItem(OPENED, 'yes')
    } catch {
      // Storage is blocked: the bar simply shows again next time.
    }
  }, [ready])

  useEffect(() => {
    if (ready) return
    let left = false
    void loadControl('progress')
      .then(() =>
        loadControls((done, total) => {
          if (!left) setProgress(done / total)
        }),
      )
      .then(() => {
        // No waiting for the bar after a reload, or if less motion is wanted.
        if (!left && (quiet || reducedMotion())) setReady(true)
      })
    return () => {
      left = true
    }
  }, [ready, quiet])

  if (ready) return children
  if (quiet) return null
  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col items-center justify-center gap-4 p-4">
      <p className="text-3xl font-extrabold italic">ReComp</p>
      <LoadingBar
        label="Opening ReComp"
        progress={progress}
        onDone={() => setReady(true)}
      />
    </main>
  )
}
