import { useCallback, useEffect, useState } from 'react'
import { fetchSignedIn, signOut } from './auth/api'
import SignIn from './auth/SignIn'

type View = 'loading' | 'signed-out' | 'signed-in' | 'error'

const BUTTON =
  'mt-4 min-h-11 rounded-lg border border-[#6b6382] px-4 font-semibold disabled:opacity-60'

export default function App() {
  const [view, setView] = useState<View>('loading')
  const [signingOut, setSigningOut] = useState(false)
  const [signOutFailed, setSignOutFailed] = useState(false)

  const check = useCallback(() => {
    fetchSignedIn().then(
      (signedIn) => setView(signedIn ? 'signed-in' : 'signed-out'),
      () => setView('error'),
    )
  }, [])

  useEffect(check, [check])

  // Also used after sign-in, so "signed in" is only shown once the session works.
  const checkAgain = () => {
    setView('loading')
    check()
  }

  const handleSignOut = () => {
    setSigningOut(true)
    setSignOutFailed(false)
    signOut()
      .then(
        () => setView('signed-out'),
        () => setSignOutFailed(true),
      )
      .finally(() => setSigningOut(false))
  }

  return (
    <main className="p-4">
      <h1 className="text-2xl font-bold">ReComp</h1>
      {view === 'loading' && <p className="mt-4">Checking sign-in…</p>}
      {view === 'error' && (
        <>
          <p role="alert" className="mt-4">
            <span aria-hidden="true">⚠ </span>
            Could not check sign-in. Check your connection.
          </p>
          <button type="button" className={BUTTON} onClick={checkAgain}>
            Retry
          </button>
        </>
      )}
      {view === 'signed-out' && <SignIn onSignedIn={checkAgain} />}
      {view === 'signed-in' && (
        <>
          <p className="mt-4">You are signed in.</p>
          {signOutFailed && (
            <p role="alert" className="mt-4">
              <span aria-hidden="true">⚠ </span>
              Not signed out. Try again.
            </p>
          )}
          <button
            type="button"
            className={BUTTON}
            onClick={handleSignOut}
            disabled={signingOut}
          >
            Sign out
          </button>
        </>
      )}
    </main>
  )
}
