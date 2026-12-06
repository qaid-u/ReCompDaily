// AC-035: a file is offered only when all of it arrived.
import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '../App'
import { calls, reply, startFakeApi, stopFakeApi } from '../testing'

const file = {
  format: 'recomp-export',
  version: 3,
  exported_at: '2026-01-15T23:30:00+08:00',
  counts: {
    meals: 1,
    meal_items: 2,
    target_sets: 0,
    day_settings: 1,
    weights: 1,
    saved_foods: 1,
    saved_food_items: 1,
  },
  meals: [{ items: [{ kcal: '999999.99' }, {}] }],
  target_sets: [],
  day_settings: [{}],
  weights: [{}],
  saved_foods: [{ items: [{}] }],
}
const make = vi.fn((blob: Blob) => `blob:file-${blob.size}`)
const revoke = vi.fn()

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  // jsdom has no object URLs.
  URL.createObjectURL = make as typeof URL.createObjectURL
  URL.revokeObjectURL = revoke
  make.mockClear()
  revoke.mockClear()
})
afterEach(stopFakeApi)

async function openSettings() {
  window.location.hash = '#settings'
  render(<App />)
  fireEvent.click(await screen.findByRole('tab', { name: 'My data' }))
}
const section = () =>
  within(screen.getByRole('region', { name: 'Export your data' }))
const press = (name: string) =>
  fireEvent.click(section().getByRole('button', { name }))
const link = () => section().queryByRole('link', { name: 'Download file' })
const requests = () => calls.filter((call) => call.key === 'GET /export')

/** Answers the export with exactly this text. */
function exportText(text: string, status = 200) {
  const fake = globalThis.fetch
  vi.stubGlobal('fetch', (url: string, init: RequestInit) =>
    url === '/api/v1/export'
      ? Promise.resolve(new Response(text, { status }))
      : fake(url, init),
  )
}

test('nothing is exported until asked for', async () => {
  await openSettings()

  expect(requests()).toHaveLength(0)
  expect(link()).toBeNull()
  expect(section().getByText(/is not encrypted/)).toBeDefined()
})

test('a whole export is offered as a file with the text as it arrived', async () => {
  const sent = JSON.stringify(file, null, 2)
  await openSettings()
  exportText(sent)

  press('Prepare export')

  await section().findByText(
    /File ready: 1 meal, 2 items, 0 target sets, 1 day type, 1 weight, 1 saved food\./,
  )
  expect(link()?.getAttribute('download')).toBe('recomp-export-2026-01-15.json')
  expect(link()?.getAttribute('href')).toMatch(/^blob:/)
  const blob = make.mock.calls[0][0]
  expect(blob.type).toBe('application/json')
  expect(await blob.text()).toBe(sent)
})

test.each([
  ['a server error', JSON.stringify({ code: 'internal_error' }), 500],
  ['a cut-off reply', JSON.stringify(file).slice(0, -20), 200],
  ['a missing meal', JSON.stringify({ ...file, meals: [] }), 200],
  [
    'a missing item',
    JSON.stringify({ ...file, meals: [{ items: [{}] }] }),
    200,
  ],
  ['a missing day type', JSON.stringify({ ...file, day_settings: [] }), 200],
  ['another format', JSON.stringify({ ...file, version: 1 }), 200],
  ['a missing weight', JSON.stringify({ ...file, weights: [] }), 200],
  [
    'a missing saved food',
    JSON.stringify({ ...file, saved_foods: [{ items: [] }] }),
    200,
  ],
  ['something else', '{}', 200],
])('%s offers no file', async (_, text, status) => {
  await openSettings()
  exportText(text, status)

  press('Prepare export')

  await section().findByText(/No file was made/)
  expect(link()).toBeNull()
  expect(make).not.toHaveBeenCalled()
  expect(section().getByRole('button', { name: 'Retry' })).toBeDefined()
})

test('a lost connection can be retried, and is not retried by itself', async () => {
  await openSettings()
  press('Prepare export')
  await section().findByText(/No file was made/)
  expect(requests()).toHaveLength(1)
  reply('GET /export', { body: file })

  press('Retry')

  await section().findByText(/File ready/)
  expect(link()).not.toBeNull()
  expect(section().queryByText(/No file was made/)).toBeNull()
})

test('preparing again drops the old file, and so does leaving', async () => {
  reply('GET /export', { body: file })
  await openSettings()
  press('Prepare export')
  await section().findByText(/File ready/)
  reply('GET /export', { status: 500, body: {} })

  press('Prepare export')

  expect(link()).toBeNull() // at once, so an old file cannot pass for the new one
  expect(revoke).toHaveBeenCalledTimes(1)
  await section().findByText(/No file was made/)

  reply('GET /export', { body: file })
  press('Retry')
  await section().findByText(/File ready/)
  window.location.hash = '#today'
  await screen.findByRole('heading', { name: 'Today' })
  expect(revoke).toHaveBeenCalledTimes(2)
})

test('a second press while preparing sends nothing more', async () => {
  await openSettings()
  const fake = vi.fn(() => new Promise<Response>(() => {}))
  vi.stubGlobal('fetch', fake)

  press('Prepare export')
  press('Preparing…')

  expect(fake).toHaveBeenCalledTimes(1)
  expect(link()).toBeNull()
})

test('export is offered when the targets cannot be loaded', async () => {
  reply('GET /targets', { status: 500, body: {} })
  reply('GET /export', { body: file })
  await openSettings()
  await screen.findByText(/Could not load/)

  press('Prepare export')

  await section().findByText(/File ready/)
})
