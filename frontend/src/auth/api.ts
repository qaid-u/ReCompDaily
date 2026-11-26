export type SignInResult = 'ok' | 'wrong' | 'blocked' | 'unavailable'

export async function signIn(code: string): Promise<SignInResult> {
  const response = await fetch('/api/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ code }),
  })
  // Only 204 counts as signed in.
  if (response.status === 204) return 'ok'
  if (response.status === 401) return 'wrong'
  if (response.status === 429) return 'blocked'
  return 'unavailable'
}

export async function fetchSignedIn(): Promise<boolean> {
  const response = await fetch('/api/v1/auth/session', { cache: 'no-store' })
  if (response.status === 401) return false
  // Anything else unexpected is an error, never "signed in".
  const body: unknown = response.ok ? await response.json() : null
  if ((body as { signed_in?: unknown } | null)?.signed_in !== true) {
    throw new Error('session check failed')
  }
  return true
}

export async function signOut(): Promise<void> {
  const response = await fetch('/api/v1/auth/logout', { method: 'POST' })
  // 401 means the session had already ended.
  if (response.status !== 204 && response.status !== 401) {
    throw new Error('sign-out failed')
  }
}
