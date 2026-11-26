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

const signInButton = () => screen.findByRole('button', { name: 'Sign in' })
const signOutButton = () => screen.findByRole('button', { name: 'Sign out' })
const codeInput = () =>
  screen.getByLabelText<HTMLInputElement>(
    '6-digit code from Google Authenticator',
  )
const alertText = async () => (await screen.findByRole('alert')).textContent

async function enterCode(code: string) {
  const button = await signInButton()
  fireEvent.change(codeInput(), { target: { value: code } })
  fireEvent.click(button)
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('signed out shows only the code form', async () => {
  stubFetch(status(401))
  render(<App />)

  expect(screen.getByRole('heading', { name: 'ReComp' })).toBeDefined()
  await signInButton()
  expect(screen.getAllByRole('button')).toHaveLength(1)
  expect(codeInput().getAttribute('inputmode')).toBe('numeric')
  expect(codeInput().getAttribute('autocomplete')).toBe('one-time-code')
  expect(screen.queryByRole('link')).toBeNull()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('an accepted code signs in after the session is confirmed', async () => {
  const fetch = stubFetch(status(401), status(204), signedIn())
  render(<App />)

  await enterCode('123 456')

  await signOutButton()
  expect(fetch.mock.calls[1]).toEqual([
    '/api/v1/auth/login',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: '{"code":"123456"}',
    },
  ])
  expect(fetch.mock.calls[2]?.[0]).toBe('/api/v1/auth/session')
})

test('an accepted code without a working session stays signed out', async () => {
  const replies = stubFetch(status(401), status(204), status(401))
  render(<App />)

  await enterCode('123456')

  await vi.waitFor(() => expect(replies).toHaveBeenCalledTimes(3))
  await signInButton()
  expect(screen.queryByText('You are signed in.')).toBeNull()
})

test.each([
  ['a wrong code', status(401), 'not accepted'],
  ['too many wrong codes', status(429), 'blocked'],
  ['a server error', status(503), 'unavailable'],
  ['an unexpected success', new Response('<html></html>'), 'unavailable'],
  ['a network error', new TypeError('offline'), 'Check your connection'],
])('%s does not sign in', async (_name, reply, text) => {
  stubFetch(status(401), reply)
  render(<App />)

  await enterCode('123456')

  expect(await alertText()).toContain(text)
  expect(screen.queryByText('You are signed in.')).toBeNull()
  expect(document.activeElement).toBe(codeInput())
  await vi.waitFor(async () =>
    expect((await signInButton()).hasAttribute('disabled')).toBe(false),
  )
})

test.each(['', '12345', 'abcdef'])(
  'the incomplete code "%s" is not sent',
  async (code) => {
    const fetch = stubFetch(status(401))
    render(<App />)

    await enterCode(code)

    expect(await alertText()).toContain('Enter the 6-digit code')
    expect(fetch).toHaveBeenCalledTimes(1)
  },
)

test('a code being checked cannot be sent twice', async () => {
  const fetch = stubFetch(status(401))
  render(<App />)
  await signInButton()
  fetch.mockImplementationOnce(() => new Promise<Response>(() => {}))

  await enterCode('123456')
  const form = codeInput().closest('form')
  fireEvent.submit(form as HTMLFormElement)

  expect((await signInButton()).hasAttribute('disabled')).toBe(true)
  expect(fetch).toHaveBeenCalledTimes(2)
})

test('signing out returns to the sign-in screen', async () => {
  const fetch = stubFetch(signedIn(), status(204))
  render(<App />)

  fireEvent.click(await signOutButton())

  await signInButton()
  expect(fetch).toHaveBeenLastCalledWith('/api/v1/auth/logout', {
    method: 'POST',
  })
})

test('an already ended session also signs out', async () => {
  stubFetch(signedIn(), status(401))
  render(<App />)
  fireEvent.click(await signOutButton())
  await signInButton()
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
  expect(screen.queryByRole('textbox')).toBeNull()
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
  await signInButton()
})
