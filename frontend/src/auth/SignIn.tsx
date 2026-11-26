import { type FormEvent, useRef, useState } from 'react'
import { signIn, type SignInResult } from './api'

type Problem = Exclude<SignInResult, 'ok'> | 'incomplete' | 'offline'

const MESSAGES: Record<Problem, string> = {
  incomplete: 'Enter the 6-digit code.',
  wrong: 'That code was not accepted. Wait for a new code and try again.',
  blocked:
    'Too many wrong codes. New sign-ins are blocked for up to 24 hours. You can unlock sign-in from your computer.',
  unavailable: 'Sign-in is unavailable right now. Try again later.',
  offline: 'Could not sign in. Check your connection and try again.',
}

export default function SignIn({ onSignedIn }: { onSignedIn: () => void }) {
  const [code, setCode] = useState('')
  const [problem, setProblem] = useState<Problem | null>(null)
  const [sending, setSending] = useState(false)
  const input = useRef<HTMLInputElement>(null)

  const refuse = (reason: Problem) => {
    setProblem(reason)
    input.current?.focus()
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (sending) return
    if (code.length !== 6) {
      refuse('incomplete')
      return
    }
    setSending(true)
    setProblem(null)
    signIn(code)
      .then(
        (result) => {
          if (result === 'ok') {
            onSignedIn()
            return
          }
          setCode('') // a refused code is never worth sending again
          refuse(result)
        },
        () => refuse('offline'),
      )
      .finally(() => setSending(false))
  }

  return (
    <form className="mt-4" onSubmit={handleSubmit} noValidate>
      <label htmlFor="code" className="block font-semibold">
        6-digit code from Google Authenticator
      </label>
      <input
        id="code"
        ref={input}
        className="mt-2 block min-h-11 w-48 rounded-lg border border-[#6b6382] px-3 text-2xl tracking-widest"
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        value={code}
        // Keeps digits only, so a pasted "123 456" works.
        onChange={(event) =>
          setCode(event.target.value.replace(/[^0-9]/g, '').slice(0, 6))
        }
        aria-invalid={problem === 'incomplete' || problem === 'wrong'}
        aria-describedby={problem ? 'code-problem' : undefined}
      />
      {problem && (
        <p id="code-problem" role="alert" className="mt-2">
          <span aria-hidden="true">⚠ </span>
          {MESSAGES[problem]}
        </p>
      )}
      <button
        type="submit"
        className="mt-4 min-h-11 rounded-lg bg-[#4b35a8] px-4 font-semibold text-white disabled:opacity-60"
        disabled={sending}
      >
        Sign in
      </button>
    </form>
  )
}
