import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'

type Reply = Response | Error

const signedIn = () => Response.json({ signed_in: true })
const status = (code: number) => new Response(null, { status: code })

function stubFetch(...replies: Reply[]) {
  const fetch = vi.fn((_url: string, _init?: RequestInit) => {
    const reply = replies.shift() ?? new Error('unexpected request')
    return reply instanceof Error
      ? Promise.reject(reply)
      : Promise.resolve(reply)
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

const signInLink = () =>
  screen.findByRole('link', { name: 'Sign in with Google' })
const signOutButton = () => screen.findByRole('button', { name: 'Sign out' })

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

test('signed out shows only Google sign-in', async () => {
  stubFetch(status(401))
  render(<App />)

  expect(screen.getByRole('heading', { name: 'ReComp' })).toBeDefined()
  expect((await signInLink()).getAttribute('href')).toBe('/api/v1/auth/login')
  expect(screen.queryByRole('button')).toBeNull()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('signing out returns to the sign-in screen', async () => {
  const fetch = stubFetch(signedIn(), status(204))
  render(<App />)

  fireEvent.click(await signOutButton())

  await signInLink()
  expect(fetch).toHaveBeenLastCalledWith('/api/v1/auth/logout', {
    method: 'POST',
  })
})

test('an already ended session also signs out', async () => {
  stubFetch(signedIn(), status(401))
  render(<App />)
  fireEvent.click(await signOutButton())
  await signInLink()
})

test.each([
  ['a server error', status(503)],
  ['a network error', new TypeError('offline')],
])('failed sign-out after %s says so', async (_name, reply) => {
  stubFetch(signedIn(), reply)
  render(<App />)

  fireEvent.click(await signOutButton())

  expect((await screen.findByRole('alert')).textContent).toContain(
    'Not signed out',
  )
  expect(screen.queryByRole('link')).toBeNull()
})

test.each([
  ['a server error', status(503)],
  ['a network error', new TypeError('offline')],
  ['an HTML page', new Response('<html></html>')],
  ['an unexpected body', Response.json({ signed_in: false })],
])('%s never counts as signed in and can be retried', async (_name, reply) => {
  stubFetch(reply, status(401))
  render(<App />)

  expect((await screen.findByRole('alert')).textContent).toContain(
    'Could not check sign-in',
  )
  expect(screen.queryByText('You are signed in.')).toBeNull()

  fireEvent.click(screen.getByRole('button', { name: 'Retry' }))
  await signInLink()
})

test.each([
  ['cancelled', 'cancelled'],
  ['denied', 'not allowed'],
  ['failed', 'Sign-in failed'],
  ['unavailable', 'unavailable'],
  ['toString', 'Sign-in failed'],
  ['<script>x</script>', 'Sign-in failed'],
])('error code %s shows a fixed message once', async (code, text) => {
  window.history.replaceState(null, '', `/?auth_error=${code}`)
  stubFetch(status(401))
  render(<App />)

  expect((await screen.findByRole('alert')).textContent).toContain(text)
  expect(window.location.search).toBe('')
})
