import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '../App'
import {
  calls,
  noMeals,
  problem,
  reply,
  startFakeApi,
  stopFakeApi,
  unreachable,
} from '../testing'

const rice = {
  id: '00000000-0000-4000-8000-00000000000a',
  name: 'Rice',
  quantity: '150.00',
  unit: 'g',
  kcal: '195.10',
  protein_g: '4.10',
  carbs_g: '42.20',
  fat_g: '0.00',
}
const totals = {
  kcal: '195.10',
  protein_g: '4.10',
  carbs_g: '42.20',
  fat_g: '0.00',
}
const meal = {
  id: '00000000-0000-4000-8000-000000000001',
  logged_at: '2026-01-15T13:05:00+08:00',
  local_date: '2026-01-15',
  items: [rice],
  totals,
}
const oneMeal = { date: '2026-01-15', meals: [meal], totals }

type Sent = { id: string; items: Record<string, string>[] }
const saves = () =>
  calls.filter((call) => call.key === 'POST /meals').map((c) => c.body as Sent)

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  reply('GET /days/2026-01-15', {
    body: { date: '2026-01-15', day_type: 'rest', target: null },
  })
  reply('GET /days/2026-01-15/meals', { body: noMeals })
})
afterEach(stopFakeApi)

const go = (hash: string) => {
  window.location.hash = hash
}
const itemGroup = (number: number) =>
  within(screen.getByRole('group', { name: `Item ${number}` }))
const input = (number: number, label: string | RegExp) =>
  itemGroup(number).getByLabelText(label) as HTMLInputElement
const type = (number: number, label: string | RegExp, value: string) =>
  fireEvent.change(input(number, label), { target: { value } })
const button = (name: string) =>
  screen.getByRole('button', { name }) as HTMLButtonElement
const press = (name: string) => fireEvent.click(button(name))

function fillRice(number = 1) {
  type(number, 'Name', ' Rice ')
  type(number, 'Quantity', '150')
  type(number, /^Unit/, 'g')
  type(number, 'Calories (kcal)', '195.1')
  type(number, 'Protein (g)', '4.1')
  type(number, 'Carbs (g)', '42.2')
  type(number, 'Fat (g)', '0')
}

async function openAdd() {
  go('#add')
  render(<App />)
  await screen.findByRole('button', { name: 'Save meal' })
}

test('today lists meals with the backend totals', async () => {
  reply('GET /days/2026-01-15/meals', { body: oneMeal })

  render(<App />)

  expect(
    await screen.findByText('Eaten: 195.1 kcal · P 4.1 g · C 42.2 g · F 0 g'),
  ).toBeDefined()
  expect(screen.getByText('Rice, 150 g')).toBeDefined()
  expect(screen.getByRole('heading', { name: /1:05/ })).toBeDefined()
})

test('if the meals cannot load, no part of the day is shown', async () => {
  unreachable('GET /days/2026-01-15/meals')

  render(<App />)

  await screen.findByRole('button', { name: 'Retry' })
  expect(screen.queryByText('No meals yet.')).toBeNull()
  expect(screen.queryByRole('radio')).toBeNull()
})

test('a saved meal returns to today and leaves an empty form', async () => {
  reply('POST /meals', { status: 201, body: meal })
  render(<App />)
  const add = await screen.findByRole('link', { name: 'Add meal' })
  expect(screen.getByText('No meals yet.')).toBeDefined()
  expect(add.getAttribute('href')).toBe('#add')
  go('#add')
  await screen.findByText(/Not saved yet/)
  fillRice()
  reply('GET /days/2026-01-15/meals', { body: oneMeal })

  press('Save meal')

  await screen.findByText('✓ Meal saved')
  await screen.findByText('Rice, 150 g')
  // Text goes as typed, apart from the spaces around it.
  expect(saves()).toHaveLength(1)
  expect(saves()[0].id).toMatch(/^[0-9a-f-]{36}$/)
  expect(saves()[0].items).toEqual([
    {
      name: 'Rice',
      quantity: '150',
      unit: 'g',
      kcal: '195.1',
      protein_g: '4.1',
      carbs_g: '42.2',
      fat_g: '0',
    },
  ])

  go('#add')
  await screen.findByText(/Not saved yet/)
  expect(input(1, 'Name').value).toBe('')
  expect(screen.queryByText('✓ Meal saved')).toBeNull()
})

test('field errors mark the right item and keep the draft', async () => {
  reply(
    'POST /meals',
    problem(
      'validation_error',
      ['body.items.1.quantity', 'Input should be greater than 0'],
      ['body.items.1.name', 'Field required'],
    ),
  )
  await openAdd()
  fillRice()
  press('Add another item')
  type(2, 'Quantity', '0')

  press('Save meal')

  await screen.findByText('Not saved.')
  await waitFor(() => expect(document.activeElement).toBe(input(2, 'Name')))
  expect(input(2, 'Quantity').getAttribute('aria-invalid')).toBe('true')
  expect(input(1, 'Quantity').getAttribute('aria-invalid')).toBeNull()
  expect(input(1, 'Name').value).toBe(' Rice ')
  expect(input(2, 'Quantity').value).toBe('0')
  expect(saves()[0].items[1]).toEqual({ quantity: '0' })
})

test('after an unconfirmed save, saving again sends the same ID', async () => {
  await openAdd()
  fillRice()

  press('Save meal')

  await screen.findByText(/will not make a second copy/)
  expect(input(1, 'Name').value).toBe(' Rice ')
  expect(saves()).toHaveLength(1) // never retried by itself

  reply('POST /meals', { body: meal })
  press('Save meal')

  await screen.findByText('✓ Meal saved')
  expect(saves()[1]).toEqual(saves()[0])
})

test('an ID the server already has is explained, then replaced', async () => {
  reply('POST /meals', problem('meal_id_reused'), {
    status: 201,
    body: meal,
  })
  await openAdd()
  fillRice()

  press('Save meal')

  await screen.findByText(/earlier try already saved this entry/)
  expect(input(1, 'Name').value).toBe(' Rice ')

  press('Save meal')

  await screen.findByText('✓ Meal saved')
  expect(saves()[1].id).not.toBe(saves()[0].id)
})

test('the draft stays while you look at other screens', async () => {
  await openAdd()
  fillRice()
  press('Add another item')
  type(2, 'Name', 'Egg')

  go('#settings')
  await screen.findByRole('heading', { name: 'Settings' })
  go('#add')
  await screen.findByRole('button', { name: 'Save meal' })

  expect(input(1, 'Name').value).toBe(' Rice ')
  expect(input(2, 'Name').value).toBe('Egg')
})

test('items can be added up to twenty and removed down to one', async () => {
  await openAdd()
  expect(screen.queryByRole('button', { name: /Remove item/ })).toBeNull()

  for (let count = 1; count < 20; count++) press('Add another item')

  expect(screen.getAllByRole('group')).toHaveLength(20)
  expect(button('Add another item').disabled).toBe(true)
  expect(screen.getByText('An entry can have up to 20 items.')).toBeDefined()

  type(1, 'Name', 'first')
  type(3, 'Name', 'third')
  press('Remove item 2')

  expect(input(1, 'Name').value).toBe('first')
  expect(input(2, 'Name').value).toBe('third')
  expect(screen.getAllByRole('group')).toHaveLength(19)
})

test('a save in progress locks the draft and does not move you later', async () => {
  await openAdd()
  fillRice()
  let finish: (response: Response) => void = () => {}
  const fake = globalThis.fetch
  vi.stubGlobal('fetch', (url: string, init: RequestInit) =>
    init.method === 'POST'
      ? new Promise<Response>((resolve) => (finish = resolve))
      : fake(url, init),
  )

  press('Save meal')
  await screen.findByRole('button', { name: 'Saving…' })
  type(1, 'Name', 'changed')
  press('Add another item')

  expect(input(1, 'Name').value).toBe(' Rice ')
  expect(screen.getAllByRole('group')).toHaveLength(1)

  go('#settings')
  await screen.findByRole('heading', { name: 'Settings' })
  finish(new Response(JSON.stringify(meal), { status: 201 }))
  await new Promise((resolve) => setTimeout(resolve, 0))

  expect(window.location.hash).toBe('#settings')
  go('#add')
  await screen.findByRole('button', { name: 'Save meal' })
  expect(input(1, 'Name').value).toBe('')
})

test('a meal for a past day is saved with that date and returns to it', async () => {
  const past = { date: '2026-01-10', day_type: 'rest', target: null }
  reply('GET /days/2026-01-10', { body: past })
  reply('GET /days/2026-01-10/meals', {
    body: { ...noMeals, date: '2026-01-10' },
  })
  reply('POST /meals', { status: 201, body: meal })
  go('#history/2026-01-10')
  render(<App />)
  const link = await screen.findByRole('link', {
    name: 'Add meal to this day',
  })
  expect(link.getAttribute('href')).toBe('#add/2026-01-10')

  fireEvent.click(link)
  await screen.findByText(/It is saved on .*10.*12:00/)
  fillRice()
  press('Save meal')

  await screen.findByText('✓ Meal saved')
  expect(saves()[0]).toMatchObject({ day: '2026-01-10' })
  expect(window.location.hash).toBe('#history/2026-01-10')
})

test('adding to today sends no date', async () => {
  reply('POST /meals', { status: 201, body: meal })
  await openAdd()
  fillRice()

  press('Save meal')

  await screen.findByText('✓ Meal saved')
  expect(saves()[0]).not.toHaveProperty('day')
})
