// Saved foods: FR-015, AC-024, AC-026.
import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test } from 'vitest'
import App from '../App'
import {
  calls,
  noMeals,
  problem,
  reply,
  startFakeApi,
  stopFakeApi,
} from '../testing'

const rice = {
  id: 'a',
  name: 'Rice',
  quantity: '150.00',
  unit: 'g',
  kcal: '195.10',
  protein_g: '4.10',
  carbs_g: '42.20',
  fat_g: '0.10',
}
const lemak = {
  id: 'f1',
  name: 'Nasi lemak',
  name_key: 'nasi lemak',
  items: [rice, { ...rice, id: 'b', name: 'Egg' }],
  totals: {
    kcal: '390.20',
    protein_g: '8.20',
    carbs_g: '84.40',
    fat_g: '0.20',
  },
}
const roti = { ...lemak, id: 'f2', name: 'Roti', name_key: 'roti' }

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  reply('GET /days/2026-01-15', {
    body: { date: '2026-01-15', day_type: 'rest', target: null },
  })
  reply('GET /days/2026-01-15/meals', { body: noMeals })
  reply('GET /saved-foods', { body: [lemak, roti] })
})
afterEach(stopFakeApi)

async function openAdd() {
  window.location.hash = '#add'
  render(<App />)
  await screen.findByRole('button', { name: 'Save meal' })
}
const estimate = (text: string) => {
  fireEvent.change(screen.getByLabelText('What did you eat?'), {
    target: { value: text },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Estimate' }))
}
const noAi = () =>
  expect(calls.some((c) => c.key.startsWith('POST /estimates'))).toBe(false)

test('picking a saved food copies its items into the form and logs nothing', async () => {
  await openAdd()

  const list = await screen.findByRole('region', { name: 'Saved foods' })
  fireEvent.click(
    within(list).getByRole('button', { name: /Use saved food: Nasi lemak/ }),
  )

  await screen.findByRole('group', { name: 'Item 2' })
  expect(screen.getByDisplayValue('Egg')).toBeDefined()
  expect(calls.some((c) => c.key === 'POST /meals')).toBe(false)
  noAi()
})

test('the list can be searched by name', async () => {
  await openAdd()
  const list = await screen.findByRole('region', { name: 'Saved foods' })

  fireEvent.change(within(list).getByLabelText('Search saved foods'), {
    target: { value: ' ROT ' },
  })

  expect(within(list).getAllByRole('listitem')).toHaveLength(1)
  expect(within(list).getByText('Roti')).toBeDefined()
})

test('text equal to a saved name is offered with no AI call, and only fills the form', async () => {
  await openAdd()
  await screen.findByRole('region', { name: 'Saved foods' })

  estimate('  NASI   Lemak ')

  const offer = await screen.findByRole('group', { name: 'Saved food found' })
  noAi()
  expect(screen.queryByDisplayValue('Egg')).toBeNull() // not added yet
  fireEvent.click(within(offer).getByRole('button', { name: 'Use saved food' }))
  await screen.findByRole('group', { name: 'Item 2' })
  expect(calls.some((c) => c.key === 'POST /meals')).toBe(false)
  noAi()
})

test('only similar text is not matched: the estimate is asked for as usual', async () => {
  reply('POST /estimates', { body: { items: [{ ...rice, flagged: false }] } })
  await openAdd()
  await screen.findByRole('region', { name: 'Saved foods' })

  estimate('nasi lemaks')

  await screen.findByDisplayValue('Rice')
  expect(screen.queryByRole('group', { name: 'Saved food found' })).toBeNull()
  expect(calls.filter((c) => c.key === 'POST /estimates')).toHaveLength(1)
})

test('a saved food replaces typed items only after the owner agrees', async () => {
  await openAdd()
  const list = await screen.findByRole('region', { name: 'Saved foods' })
  // The first Name field is the item's; the reusable-meal name comes later.
  fireEvent.change(screen.getAllByLabelText('Name')[0], {
    target: { value: 'x' },
  })

  fireEvent.click(
    within(list).getByRole('button', { name: /Use saved food: Roti/ }),
  )

  fireEvent.click(await screen.findByRole('button', { name: 'Replace it' }))
  await screen.findByRole('group', { name: 'Item 2' })
})

test('saving as a reusable meal sends the typed items and logs nothing', async () => {
  reply('POST /saved-foods', { status: 201, body: lemak })
  await openAdd()
  const fields = screen.getAllByLabelText('Name')
  fireEvent.change(fields[0], { target: { value: 'Rice' } })
  fireEvent.change(screen.getByLabelText(/^Quantity/), {
    target: { value: '1' },
  })
  fireEvent.change(screen.getByLabelText(/^Unit/), { target: { value: 'g' } })

  fireEvent.click(
    screen.getByRole('button', { name: 'Save this as a reusable meal' }),
  )
  const section = screen.getByRole('region', { name: 'Save as reusable meal' })
  fireEvent.change(within(section).getByLabelText('Name'), {
    target: { value: ' Nasi lemak ' },
  })
  fireEvent.click(
    within(section).getByRole('button', { name: 'Save as reusable meal' }),
  )

  await within(section).findByText(/Saved as Nasi lemak/)
  const body = calls.find((c) => c.key === 'POST /saved-foods')?.body as {
    name: string
    items: { name: string }[]
  }
  expect(body.name).toBe(' Nasi lemak ') // the backend trims it
  expect(body.items[0].name).toBe('Rice')
  expect(calls.some((c) => c.key === 'POST /meals')).toBe(false)
})

test('a duplicate name is explained and the typed meal is kept', async () => {
  reply('POST /saved-foods', {
    ...problem('saved_food_name_taken'),
    status: 409,
  })
  await openAdd()
  fireEvent.change(screen.getAllByLabelText('Name')[0], {
    target: { value: 'Rice' },
  })
  fireEvent.click(
    screen.getByRole('button', { name: 'Save this as a reusable meal' }),
  )
  const section = screen.getByRole('region', { name: 'Save as reusable meal' })
  fireEvent.change(within(section).getByLabelText('Name'), {
    target: { value: 'roti' },
  })

  fireEvent.click(
    within(section).getByRole('button', { name: 'Save as reusable meal' }),
  )

  await within(section).findByText(/already has this name/)
  expect(screen.getByDisplayValue('Rice')).toBeDefined()
})
