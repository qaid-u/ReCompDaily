import { fireEvent, render, screen, within } from '@testing-library/react'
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

const ID = '00000000-0000-4000-8000-000000000001'
const item = (end: string, name: string) => ({
  id: `00000000-0000-4000-8000-00000000000${end}`,
  name,
  quantity: '150.00',
  unit: 'g',
  kcal: '195.10',
  protein_g: '4.10',
  carbs_g: '42.20',
  fat_g: '0.00',
})
const rice = item('a', 'Rice')
const egg = item('b', 'Egg')
const totals = {
  kcal: '390.20',
  protein_g: '8.20',
  carbs_g: '84.40',
  fat_g: '0.00',
}
const meal = {
  id: ID,
  logged_at: '2026-01-15T13:05:00+08:00',
  local_date: '2026-01-15',
  items: [rice, egg],
  totals,
}

type Sent = { items: Record<string, string>[] }
const saves = () =>
  calls.filter((c) => c.key === `PUT /meals/${ID}`).map((c) => c.body as Sent)

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  reply('GET /days/2026-01-15', {
    body: { date: '2026-01-15', day_type: 'rest', target: null },
  })
  reply('GET /days/2026-01-15/meals', {
    body: { date: '2026-01-15', meals: [meal], totals },
  })
  reply(`GET /meals/${ID}`, { body: meal })
})
afterEach(stopFakeApi)

const go = (hash: string) => {
  window.location.hash = hash
}
const input = (number: number, label: string | RegExp) =>
  within(screen.getByRole('group', { name: `Item ${number}` })).getByLabelText(
    label,
  ) as HTMLInputElement
const type = (number: number, label: string | RegExp, value: string) =>
  fireEvent.change(input(number, label), { target: { value } })
const press = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

async function openEdit() {
  go(`#edit/${ID}`)
  render(<App />)
  await screen.findByRole('button', { name: 'Save changes' })
}

test('each meal on today links to its edit screen', async () => {
  render(<App />)

  const link = await screen.findByRole('link', { name: /Edit meal at 1:05/ })

  expect(link.getAttribute('href')).toBe(`#edit/${ID}`)
})

test('an edit sends every item, keeping IDs, and returns to today', async () => {
  reply(`PUT /meals/${ID}`, { body: meal })
  await openEdit()
  expect(input(1, 'Quantity').value).toBe('150')
  expect(input(2, 'Name').value).toBe('Egg')
  press('Remove item 1')
  type(1, 'Name', 'Boiled egg')
  press('Add another item')
  type(2, 'Name', 'Water')

  press('Save changes')

  await screen.findByText('✓ Changes saved')
  expect(window.location.hash).toBe('#today')
  const [kept, extra] = saves()[0].items
  expect(kept).toEqual({
    ...egg,
    name: 'Boiled egg',
    quantity: '150',
    kcal: '195.1',
    protein_g: '4.1',
    carbs_g: '42.2',
    fat_g: '0',
  })
  expect(extra).toEqual({ id: extra.id, name: 'Water' })
  expect(extra.id).toMatch(/^[0-9a-f-]{36}$/)
  expect([rice.id, egg.id]).not.toContain(extra.id)
})

test('after an unconfirmed edit, saving again sends the same items', async () => {
  await openEdit()
  press('Add another item')
  type(3, 'Name', 'Water')

  press('Save changes')

  await screen.findByText(/sending it twice is safe/)
  expect(input(3, 'Name').value).toBe('Water')
  expect(saves()).toHaveLength(1) // never retried by itself

  reply(`PUT /meals/${ID}`, { body: meal })
  press('Save changes')

  await screen.findByText('✓ Changes saved')
  expect(saves()[1]).toEqual(saves()[0])
})

test('a rejected edit marks the field and keeps what was typed', async () => {
  reply(
    `PUT /meals/${ID}`,
    problem('validation_error', [
      'body.items.1.quantity',
      'Input should be greater than 0',
    ]),
  )
  await openEdit()
  type(2, 'Quantity', '0')

  press('Save changes')

  await screen.findByText('Not saved.')
  expect(input(2, 'Quantity').getAttribute('aria-invalid')).toBe('true')
  expect(input(2, 'Quantity').value).toBe('0')
  expect(window.location.hash).toBe(`#edit/${ID}`)
})

test('a meal removed in the meantime is explained', async () => {
  reply(`PUT /meals/${ID}`, problem('meal_not_found'))
  await openEdit()

  press('Save changes')

  await screen.findByText(/was removed, so your changes were not saved/)
})

test('a removed meal has no form, and a failed load can be retried', async () => {
  unreachable(`GET /meals/${ID}`)
  go(`#edit/${ID}`)
  render(<App />)
  const retry = await screen.findByRole('button', { name: 'Retry' })
  expect(screen.queryByRole('group')).toBeNull()
  reply(`GET /meals/${ID}`, problem('meal_not_found'))

  fireEvent.click(retry)

  await screen.findByText('This meal was removed or does not exist.')
  expect(screen.queryByRole('button', { name: 'Save changes' })).toBeNull()
})

test('leaving the edit screen discards unsaved changes', async () => {
  await openEdit()
  type(1, 'Name', 'changed')

  go('#today')
  await screen.findByText(/Eaten:/)
  go(`#edit/${ID}`)
  await screen.findByRole('button', { name: 'Save changes' })

  expect(input(1, 'Name').value).toBe('Rice')
  expect(saves()).toHaveLength(0)
})

const removals = () => calls.filter((c) => c.key === `DELETE /meals/${ID}`)

test('removing asks first, and keeping the meal sends nothing', async () => {
  await openEdit()

  press('Remove meal')

  const question = screen.getByRole('group', { name: 'Remove this meal?' })
  expect(document.activeElement).toBe(question)
  expect(screen.getByText(/the app cannot bring it back/)).toBeDefined()
  press('Keep meal')
  expect(document.activeElement).toBe(
    screen.getByRole('button', { name: 'Remove meal' }),
  )
  expect(removals()).toHaveLength(0)
})

test('a confirmed removal returns to today without the meal', async () => {
  reply(`DELETE /meals/${ID}`, { status: 204, body: null })
  await openEdit()
  press('Remove meal')
  reply('GET /days/2026-01-15/meals', { body: noMeals })

  press('Yes, remove meal')

  await screen.findByText('✓ Meal removed')
  await screen.findByText('No meals yet.')
  expect(window.location.hash).toBe('#today')
  expect(removals()).toHaveLength(1)
})

test('removing an item moves focus to the item now in its place', async () => {
  const group = (number: number) =>
    screen.getByRole('group', { name: `Item ${number}` })
  await openEdit()
  press('Add another item')
  type(3, 'Name', 'Water')

  press('Remove item 2')

  expect(document.activeElement).toBe(group(2))
  expect(input(2, 'Name').value).toBe('Water')
  press('Remove item 2') // the last in the list
  expect(document.activeElement).toBe(group(1))
})

test('pressing remove on the last item again returns to the question', async () => {
  await openEdit()
  press('Remove item 2')
  const remove = screen.getByRole('button', { name: 'Remove item 1' })
  fireEvent.click(remove)
  const question = screen.getByRole('group', { name: 'Remove this meal?' })
  remove.focus()

  fireEvent.click(remove)

  expect(document.activeElement).toBe(question)
})

test('removing the last item offers to remove the meal instead', async () => {
  await openEdit()
  press('Remove item 2')

  press('Remove item 1')

  expect(screen.getByText(/needs at least one item/)).toBeDefined()
  expect(input(1, 'Name').value).toBe('Rice')
  expect(removals()).toHaveLength(0)
  // With a second item again, that explanation no longer applies.
  const add = screen.getByRole('button', { name: 'Add another item' })
  add.focus()
  fireEvent.click(add)
  expect(screen.queryByText(/needs at least one item/)).toBeNull()
  expect(document.activeElement).toBe(add) // the question does not take focus
})

test('an unconfirmed removal says so and can be tried again', async () => {
  await openEdit()
  press('Remove meal')

  press('Yes, remove meal')

  await screen.findByText(/removing it twice is harmless/)
  expect(window.location.hash).toBe(`#edit/${ID}`)
  expect(removals()).toHaveLength(1) // never retried by itself
  reply(`DELETE /meals/${ID}`, { status: 204, body: null })
  press('Yes, remove meal')
  await screen.findByText('✓ Meal removed')
})

test('the meal cannot be saved while it is being removed', async () => {
  await openEdit()
  const fake = globalThis.fetch
  vi.stubGlobal('fetch', (url: string, init: RequestInit) =>
    init.method === 'DELETE'
      ? new Promise<Response>(() => {})
      : fake(url, init),
  )
  press('Remove meal')

  press('Yes, remove meal')

  await screen.findByRole('button', { name: 'Removing…' })
  const save = screen.getByRole('button', { name: 'Save changes' })
  expect(save.matches(':disabled')).toBe(true)
  expect(input(1, 'Name').matches(':disabled')).toBe(true)
})

test('an edit that ends after you reach today makes it read again', async () => {
  await openEdit()
  let finish: (response: Response) => void = () => {}
  const fake = globalThis.fetch
  vi.stubGlobal('fetch', (url: string, init: RequestInit) =>
    init.method === 'PUT'
      ? new Promise<Response>((resolve) => (finish = resolve))
      : fake(url, init),
  )
  press('Save changes')
  await screen.findByRole('button', { name: 'Saving…' })
  go('#today')
  await screen.findByText(/Eaten:/)
  reply('GET /days/2026-01-15/meals', { body: noMeals })

  finish(new Response(JSON.stringify(meal)))

  // Today was read before the edit was stored, so it is read again.
  await screen.findByText('No meals yet.')
  expect(screen.getByText('✓ Changes saved')).toBeDefined()
  expect(window.location.hash).toBe('#today')
})

test('a refused save leaves nothing unsaved once the value is put back', async () => {
  await openEdit()
  reply(
    `PUT /meals/${ID}`,
    problem('invalid', ['body.items.0.quantity', 'Too large']),
  )

  type(1, 'Quantity', '99999999')
  press('Save changes')
  await screen.findByText('Too large')
  type(1, 'Quantity', '150')

  expect(screen.queryByText('Too large')).toBeNull()
  expect(screen.queryByRole('button', { name: 'Discard changes' })).toBeNull()
  go('#today')
  await screen.findByRole('heading', { name: 'Today' })
  expect(screen.queryByRole('link', { name: /Not saved/ })).toBeNull()
})
