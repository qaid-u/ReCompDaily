import { SIGN_IN_URL } from './api'

const MESSAGES = new Map([
  ['cancelled', 'Sign-in was cancelled.'],
  ['denied', 'That Google account is not allowed.'],
  ['failed', 'Sign-in failed. Try again.'],
  ['unavailable', 'Sign-in is unavailable right now. Try again later.'],
])

export default function SignIn({ errorCode }: { errorCode: string | null }) {
  // The code comes from the address bar, so only fixed messages are ever shown.
  const message =
    errorCode === null
      ? null
      : (MESSAGES.get(errorCode) ?? MESSAGES.get('failed'))
  return (
    <>
      {message && (
        <p role="alert" className="mt-4">
          <span aria-hidden="true">⚠ </span>
          {message}
        </p>
      )}
      <a
        href={SIGN_IN_URL}
        className="mt-4 inline-flex min-h-11 items-center rounded-lg bg-[#4b35a8] px-4 font-semibold text-white"
      >
        Sign in with Google
      </a>
    </>
  )
}
