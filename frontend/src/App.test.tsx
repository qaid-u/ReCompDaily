import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { Amounts, ByDayType, Target } from './api'
import App from './App'

// Worked example A in docs/TARGETS.md: an invented person.
const amounts = (kcal: string, carbs: string): Amounts => ({
  kcal,
  protein_g: '126.00',
  carbs_g: carbs,
  fat_g: '53.00',
})
const none: Amounts = {
  kcal: null,
  protein_g: null,
  carbs_g: null,
  fat_g: null,
}
const calculated: ByDayType = {
  rest: amounts('1910.00', '232.00'),
  gym: amounts('2190.00', '302.00'),
}
const target: Target = {
  effective_from: '2026-01-15',
  inputs: {
    weight_kg: '70.00',
    height_cm: '170.00',
    age_years: 30,
    sex: 'male',
    daily_activity: 'mostly_sitting',
    training_days_per_week: 4,
    session_minutes: 60,
    intensity: 'moderate',
    fat_loss_rate_pct: '0.25',
    body_fat_pct: null,
  },
  calculated,
  overrides: { rest: none, gym: none },
  effective: calculated,
  weekly_average_kcal: '2070',
  floor_applied: false,
}
const restDay = {
  date: '2026-01-15',
  day_type: 'rest',
  target: calculated.rest,
}

type Reply = { status?: number; body: unknown }
let replies: Record<string, Reply[]>
let calls: { key: string; body: unknown }[]

/** Each request takes the next reply listed for it. The last one repeats. */
function reply(key: string, ...listed: Reply[]) {
  replies[key] = listed
}

const problem = (code: string, ...fields: [string, string][]): Reply => ({
  status: 422,
  body: {
    code,
    errors: fields.map(([field, message]) => ({ field, message })),
  },
})

beforeEach(() => {
  replies = {}
  calls = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init: RequestInit) => {
      const key = `${init.method ?? 'GET'} ${url.replace('/api/v1', '')}`
      calls.push({ key, body: init.body && JSON.parse(init.body as string) })
      const listed = replies[key]
      if (!listed) throw new TypeError('network error')
      const { status = 200, body } =
        listed.length > 1 ? listed.shift()! : listed[0]
      return new Response(JSON.stringify(body), { status })
    }),
  )
  window.location.hash = ''
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const current = (saved: Target | null) => ({
  body: { today: '2026-01-15', target: saved },
})
const radio = (name: string) =>
  screen.getByRole('radio', { name }) as HTMLInputElement
const field = (name: string | RegExp) =>
  screen.getByLabelText(name) as HTMLInputElement
const type = (name: string | RegExp, value: string) =>
  fireEvent.change(field(name), { target: { value } })
const save = () =>
  fireEvent.click(screen.getByRole('button', { name: 'Save targets' }))
const sent = (key: string) => calls.find((call) => call.key === key)?.body

async function openSettings(saved: Target | null) {
  reply('GET /targets', current(saved))
  window.location.hash = '#settings'
  render(<App />)
  await screen.findByLabelText('Weight (kg)')
}

test('today shows the rest target and keeps a saved switch to gym', async () => {
  reply('GET /targets', current(target))
  reply('GET /days/2026-01-15', { body: restDay })
  reply('PUT /days/2026-01-15/day-type', {
    body: { ...restDay, day_type: 'gym', target: calculated.gym },
  })

  render(<App />)

  expect(screen.getByRole('status').textContent).toBe('Loading')
  await screen.findByText('1910')
  expect(radio('Rest').checked).toBe(true)

  fireEvent.click(radio('Gym'))

  await screen.findByText('2190')
  expect(radio('Gym').checked).toBe(true)
  expect(sent('PUT /days/2026-01-15/day-type')).toEqual({ day_type: 'gym' })
  expect(screen.getByText('✓ Saved')).toBeDefined()
})

test('a failed switch leaves the day as it was and says so', async () => {
  reply('GET /targets', current(target))
  reply('GET /days/2026-01-15', { body: restDay })

  render(<App />)
  await screen.findByText('1910')
  fireEvent.click(radio('Gym'))

  await screen.findByText(/Not saved\. Still showing a rest day\./)
  expect(radio('Rest').checked).toBe(true)
  expect(screen.getByText('1910')).toBeDefined()
})

test('without targets, today links to Settings', async () => {
  reply('GET /targets', current(null))
  reply('GET /days/2026-01-15', { body: { ...restDay, target: null } })

  render(<App />)

  const link = await screen.findByRole('link', {
    name: 'Set them in Settings',
  })
  expect(link.getAttribute('href')).toBe('#settings')
})

test('a load error offers a retry', async () => {
  render(<App />)
  const retry = await screen.findByRole('button', { name: 'Retry' })
  expect(screen.queryByRole('radio')).toBeNull()

  reply('GET /targets', current(target))
  reply('GET /days/2026-01-15', { body: restDay })
  fireEvent.click(retry)

  await screen.findByText('1910')
})

test('coming back to the page reads today again', async () => {
  reply('GET /targets', current(target))
  reply('GET /days/2026-01-15', { body: restDay })
  render(<App />)
  await screen.findByText('1910')
  const before = calls.length

  fireEvent(document, new Event('visibilitychange'))

  await screen.findByText('1910')
  expect(calls.length).toBe(before + 2)
})

test('the first save sends text and shows the calculated targets', async () => {
  await openSettings(null)
  reply('PUT /targets', { body: target })
  expect(screen.getByText(/Not for anyone under 19/)).toBeDefined()
  expect(field(/Fat loss per week/).value).toBe('0.25')

  type('Weight (kg)', '70')
  fireEvent.click(radio('Male'))
  save()

  await screen.findByText(/These targets apply from today/)
  expect(sent('PUT /targets')).toEqual({
    inputs: { weight_kg: '70', sex: 'male', fat_loss_rate_pct: '0.25' },
    overrides: { rest: {}, gym: {} },
  })
  expect(screen.getByText('Weekly average: 2070 kcal per day')).toBeDefined()
  expect(screen.queryByText(/minimum calorie level/)).toBeNull()
})

test('field errors keep what was typed and focus the first one', async () => {
  await openSettings(null)
  reply(
    'PUT /targets',
    problem(
      'validation_error',
      ['body.inputs.height_cm', 'Field required'],
      ['body.inputs.weight_kg', 'Input should be greater than 0'],
    ),
  )

  type('Weight (kg)', '0')
  save()

  await screen.findByText('Not saved.')
  expect(field('Weight (kg)').value).toBe('0')
  expect(field('Weight (kg)').getAttribute('aria-invalid')).toBe('true')
  await waitFor(() => expect(document.activeElement).toBe(field('Weight (kg)')))
  expect(screen.getByText('Input should be greater than 0')).toBeDefined()
  expect(screen.getByText('Field required')).toBeDefined()
  expect(screen.getByText('No targets yet. Fill in the form and save.'))
})

test('an unreachable app keeps what was typed and does not retry', async () => {
  await openSettings(target)

  type('Weight (kg)', '71')
  save()

  await screen.findByText('Not saved.')
  expect(field('Weight (kg)').value).toBe('71')
  expect(calls.filter((call) => call.key === 'PUT /targets')).toHaveLength(1)
})

test('the form cannot be changed while it is saving', async () => {
  await openSettings(target)
  vi.stubGlobal('fetch', () => new Promise(() => {}))

  save()
  await screen.findByRole('button', { name: 'Saving…' })
  fireEvent.click(radio('Female'))
  type(/Training intensity/, 'light')

  expect(radio('Male').checked).toBe(true)
  expect(field(/Training intensity/).value).toBe('moderate')
})

test('when nothing can be calculated, the form asks for overrides', async () => {
  await openSettings(null)
  reply(
    'PUT /targets',
    problem('override_required', ['body.overrides.rest.kcal', 'required']),
  )

  save()

  await screen.findByText(/Fill in all eight overrides/)
  const input = field('Rest day Calories (kcal) override')
  expect(input.getAttribute('aria-invalid')).toBe('true')
})

test('a saved override is shown, kept, and removed by Reset', async () => {
  const override = { ...none, kcal: '1800.00' }
  await openSettings({
    ...target,
    overrides: { rest: override, gym: none },
    effective: {
      ...calculated,
      rest: { ...calculated.rest, kcal: '1800.00' },
    },
  })
  reply('PUT /targets', { body: target })
  const input = field('Rest day Calories (kcal) override')
  expect(input.value).toBe('1800')
  expect(screen.getByText('(your override)')).toBeDefined()
  expect(screen.getByText('Last calculated: 1910')).toBeDefined()

  save()
  await screen.findByText(/These targets apply from today/)
  expect(sent('PUT /targets')).toMatchObject({
    inputs: { weight_kg: '70', age_years: '30' },
    overrides: { rest: { kcal: '1800' }, gym: {} },
  })
  // The saved reply had no override, so the field is now empty.
  expect(input.value).toBe('')

  type('Rest day Calories (kcal) override', '0')
  fireEvent.click(
    screen.getByRole('button', { name: 'Reset Rest day Calories (kcal)' }),
  )
  expect(input.value).toBe('')
  expect(screen.queryByText(/These targets apply from today/)).toBeNull()
})

test('says when the calorie minimum applied', async () => {
  await openSettings({ ...target, floor_applied: true })

  expect(screen.getByText(/fat-loss rate will not be met/)).toBeDefined()
})
