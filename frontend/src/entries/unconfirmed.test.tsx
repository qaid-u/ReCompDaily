// Saves and removals that are slow or fail after the owner has moved on.
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '../App'
import { calls, reply, startFakeApi, stopFakeApi } from '../testing'

const ID = '00000000-0000-4000-8000-000000000001'
const OTHER = '00000000-0000-4000-8000-000000000002'
const item = (end: string, name: string) => ({
  id: `00000000-0000-4000-8000-0000000000${end}`,
  name,
  quantity: '150.00',
  unit: 'g',
  kcal: '195.10',
  protein_g: '4.10',
  carbs_g: '42.20',
  fat_g: '0.00',
})
const totals = {
  kcal: '195.10',
  protein_g: '4.10',
  carbs_g: '42.20',
  fat_g: '0.00',
}
const meal = {
  id: ID,
  logged_at: '2026-01-15T13:05:00+08:00',
  local_date: '2026-01-15',
  items: [item('0a', 'Rice')],
  totals,
}
const other = { ...meal, id: OTHER, items: [item('0b', 'Egg')] }

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  reply('GET /days/2026-01-15', {
    body: { date: '2026-01-15', day_type: 'rest', target: null },
  })
  reply('GET /days/2026-01-15/meals', {
    body: { date: '2026-01-15', meals: [meal, other], totals },
  })
  reply(`GET /meals/${ID}`, { body: meal })
  reply(`GET /meals/${OTHER}`, { body: other })
})
afterEach(stopFakeApi)

/** Keeps requests of this method waiting until the test settles them. */
function hold(method: string) {
  const fake = globalThis.fetch
  const request = {
    bodies: [] as string[],
    finish: (() => {}) as (response: Response) => void,
    fail: () => {},
    release: () => vi.stubGlobal('fetch', fake),
  }
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    if (init.method !== method) return fake(url, init)
    request.bodies.push(init.body as string)
    return new Promise<Response>((resolve, reject) => {
      request.finish = resolve
      request.fail = () => reject(new TypeError('network error'))
    })
  })
  return request
}
const ok = () => new Response(JSON.stringify(meal))

const go = async (hash: string, heading: string) => {
  window.location.hash = hash
  await screen.findByRole('heading', { name: heading })
}
/** Waits for that meal's own form: another's may still be on show for a moment. */
const openEdit = async (id = ID) => {
  window.location.hash = `#edit/${id}`
  const own = (id === ID ? meal : other).items[0].id
  await waitFor(() => {
    screen.getByRole('button', { name: /Save changes|Saving…/ })
    expect(name().id).toContain(own)
  })
}
const name = () =>
  within(screen.getByRole('group', { name: 'Item 1' })).getByLabelText(
    'Name',
  ) as HTMLInputElement
const rename = (text: string) =>
  fireEvent.change(name(), { target: { value: text } })
const press = (label: string) =>
  fireEvent.click(screen.getByRole('button', { name: label }))
const note = (text: RegExp) => screen.queryByRole('link', { name: text })
const reads = (id: string) =>
  calls.filter((call) => call.key === `GET /meals/${id}`).length
const settle = () => new Promise((resolve) => setTimeout(resolve, 0))
const CHANGES = /Not saved: your changes to the 1:05/

async function start() {
  render(<App />)
  await openEdit()
}

/** Presses Save on a changed meal, leaves for Today and lets the save fail. */
async function failAfterLeaving() {
  await start()
  rename('mine')
  const request = hold('PUT')
  press('Save changes')
  await screen.findByRole('button', { name: 'Saving…' })
  await go('#today', 'Today')
  request.fail()
  await screen.findByRole('link', { name: CHANGES })
  return request
}

test('reopening a meal while its save runs shows the same locked form', async () => {
  await start()
  rename('mine')
  const request = hold('PUT')
  press('Save changes')
  await screen.findByRole('button', { name: 'Saving…' })
  await go('#today', 'Today')
  expect(note(/Not saved/)).toBeNull() // still running

  await openEdit()

  expect(name().value).toBe('mine')
  expect(name().readOnly).toBe(true) // nothing newer can be typed and lost
  expect(reads(ID)).toBe(1) // not loaded again
  request.finish(ok())
  await screen.findByText('✓ Changes saved')
  expect(window.location.hash).toBe('#today')
})

test('a save that finishes does not reload another meal being edited', async () => {
  await start()
  const request = hold('PUT')
  press('Save changes')
  await screen.findByRole('button', { name: 'Saving…' })
  await openEdit(OTHER)
  rename('typing')

  request.finish(ok())
  await settle()

  expect(name().value).toBe('typing')
  expect(reads(OTHER)).toBe(1)
  expect(window.location.hash).toBe(`#edit/${OTHER}`)
})

test('a save that fails after leaving is reported until a retry succeeds', async () => {
  const request = await failAfterLeaving()
  expect(note(CHANGES)?.getAttribute('href')).toBe(`#edit/${ID}`)
  await go('#settings', 'Settings')
  expect(note(CHANGES)).not.toBeNull()

  await openEdit()

  expect(note(CHANGES)).toBeNull() // the screen itself says it here
  expect(screen.getByText(/Could not confirm the save/)).toBeDefined()
  expect(name().value).toBe('mine')
  expect(reads(ID)).toBe(1)
  expect(request.bodies).toHaveLength(1) // never retried by itself
  request.release()
  reply(`PUT /meals/${ID}`, { body: meal })
  press('Save changes')
  await screen.findByText('✓ Changes saved')
  expect(note(CHANGES)).toBeNull()
})

test('discarding drops the changes and the notice', async () => {
  await failAfterLeaving()
  await openEdit()

  press('Discard changes')

  await screen.findByRole('heading', { name: 'Today' })
  expect(window.location.hash).toBe('#today')
  expect(note(CHANGES)).toBeNull()
  await openEdit()
  expect(name().value).toBe('Rice')
  expect(reads(ID)).toBe(2)
})

test('after a failed save, changes stay kept even once the error is cleared', async () => {
  await start()
  rename('mine')
  expect(screen.queryByRole('button', { name: 'Discard changes' })).toBeNull()
  press('Save changes') // no reply is listed, so it fails
  await screen.findByText(/Could not confirm the save/)
  press('Add another item')
  expect(screen.queryByText(/Could not confirm the save/)).toBeNull()

  await go('#today', 'Today')

  expect(note(CHANGES)).not.toBeNull()
  await openEdit()
  expect(screen.getAllByRole('group', { name: /^Item/ })).toHaveLength(2)
})

test('two meals not saved are listed separately and each keeps its changes', async () => {
  await failAfterLeaving()
  await openEdit(OTHER)
  rename('theirs')
  const request = hold('PUT')
  press('Save changes')
  await screen.findByRole('button', { name: 'Saving…' })
  request.fail()
  await screen.findByText(/Could not confirm the save/)

  await go('#today', 'Today')

  const links = screen.getAllByRole('link', { name: /Not saved/ })
  expect(links.map((link) => link.getAttribute('href'))).toEqual([
    `#edit/${ID}`,
    `#edit/${OTHER}`,
  ])
  await openEdit(ID)
  expect(name().value).toBe('mine')
  await openEdit(OTHER)
  expect(name().value).toBe('theirs')
})

test('a removal that fails after leaving is reported until the meal is kept', async () => {
  await start()
  const request = hold('DELETE')
  press('Remove meal')
  press('Yes, remove meal')
  await screen.findByRole('button', { name: 'Removing…' })
  await go('#today', 'Today')
  request.fail()
  const failed = await screen.findByRole('link', {
    name: /Removal not confirmed: the 1:05/,
  })
  expect(failed.getAttribute('href')).toBe(`#edit/${ID}`)

  await openEdit()
  expect(screen.getByText(/removing it twice is harmless/)).toBeDefined()
  press('Keep meal')
  await settle()
  await go('#today', 'Today')

  expect(note(/Removal not confirmed/)).toBeNull()
})

test.each([
  ['PUT', '#settings', 'Settings'],
  ['PUT', '#add', 'Add meal'],
  ['DELETE', '#settings', 'Settings'],
  ['DELETE', '#add', 'Add meal'],
])('a %s that ends after you leave for %s does not move you', async (...c) => {
  const [method, hash, heading] = c
  await start()
  const request = hold(method)
  if (method === 'PUT') press('Save changes')
  else {
    press('Remove meal')
    press('Yes, remove meal')
  }
  await screen.findByRole('button', { name: /Saving…|Removing…/ })
  await go(hash, heading)

  request.finish(method === 'PUT' ? ok() : new Response(null, { status: 204 }))
  await settle()

  expect(window.location.hash).toBe(hash)
  expect(note(/Not saved|not confirmed/)).toBeNull()
})

test('a new meal that fails after leaving is reported and can be discarded', async () => {
  window.location.hash = '#add'
  render(<App />)
  await screen.findByRole('button', { name: 'Save meal' })
  rename('mine')
  const request = hold('POST')
  press('Save meal')
  await screen.findByRole('button', { name: 'Saving…' })
  await go('#today', 'Today')
  request.fail()
  const failed = await screen.findByRole('link', {
    name: /Not saved: your new meal/,
  })
  expect(failed.getAttribute('href')).toBe('#add')
  await go('#add', 'Add meal')
  expect(note(/Not saved/)).toBeNull()
  expect(name().value).toBe('mine')

  press('Discard changes')

  expect(name().value).toBe('')
  expect(document.activeElement).toBe(
    screen.getByRole('group', { name: 'Item 1' }),
  )
  rename('next')
  press('Save meal')
  const [first, second] = request.bodies.map((body) => JSON.parse(body).id)
  expect(second).not.toBe(first) // a new draft is a new entry
})
