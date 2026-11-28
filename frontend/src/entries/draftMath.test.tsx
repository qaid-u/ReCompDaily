// AC-010: totals of a draft, and values that follow the quantity.
import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test } from 'vitest'
import App from '../App'
import { calls, reply, startFakeApi, stopFakeApi } from '../testing'
import { draftTotals, hundredths, typed, valuesFor } from './draftMath'

const rice = {
  name: 'Rice',
  quantity: '150',
  unit: 'g',
  kcal: '195.1',
  protein_g: '4.1',
  carbs_g: '42.2',
  fat_g: '0',
}

test('only an amount that could be stored is read', () => {
  expect(['0', '7', '70.5', '.05', ' 1.20 '].map(hundredths)).toEqual([
    0n,
    700n,
    7050n,
    5n,
    120n,
  ])
  expect(hundredths('999999.99')).toBe(99_999_999n)
  // The backend refuses these too (backend/app/amounts.py), so nothing it would
  // store goes unread here and unscaled.
  const unread = ['', '.', '-1', '1.005', '1,5', '1e3', '1000000']
  const alsoRefused = ['300.000', '+300', '3e2', '3_00', '١٥', '１５']
  for (const text of [...unread, ...alsoRefused]) {
    expect(hundredths(text), text).toBeNull()
  }
})

test('totals are exact, and missing when any item lacks the value', () => {
  const tenth = { ...rice, kcal: '0.1', protein_g: '0.2', fat_g: '' }
  const fifth = { ...rice, kcal: '0.2', protein_g: '0.1' }

  expect(draftTotals([tenth, fifth])).toEqual({
    kcal: '0.3',
    protein_g: '0.3',
    carbs_g: '84.4',
    fat_g: null,
  })
})

test('scaled values round half up to two places', () => {
  expect(valuesFor(rice, '100', 'g')).toEqual({
    kcal: '130.07', // 130.0666…
    protein_g: '2.73', // 2.7333…
    carbs_g: '28.13', // 28.1333…
    fat_g: '0',
  })
  const half = { ...rice, quantity: '2', kcal: '1.01' }
  expect(valuesFor(half, '1', 'g').kcal).toBe('0.51') // 0.505
})

test('values follow the loaded item, not the last keystroke', () => {
  let item = { ...rice, id: 'a', loaded: rice }
  // Typing "150" again after clearing the field gives exactly the first values.
  for (const text of ['1', '', '1', '15', '150']) {
    item = typed(item, 'quantity', text) as typeof item
  }
  expect(item).toMatchObject(rice)
})

test('an unusable quantity or another unit leaves the saved values', () => {
  const item = typed({ ...rice, id: 'a', loaded: rice }, 'quantity', '300')
  expect(item.kcal).toBe('390.2')
  for (const quantity of ['', '0', 'abc']) {
    expect(typed(item, 'quantity', quantity).kcal).toBe('195.1')
  }

  const cups = typed(item, 'unit', 'cup')
  expect(cups.kcal).toBe('195.1')
  expect(typed(cups, 'quantity', '2').kcal).toBe('195.1')
  expect(typed(typed(cups, 'unit', ' g '), 'quantity', '75').kcal).toBe('97.55')
})

test('a typed value stops the scaling, and a name change does not', () => {
  const item = { ...rice, id: 'a', loaded: rice }
  expect(typed(typed(item, 'name', 'Nasi'), 'quantity', '300').kcal).toBe(
    '390.2',
  )

  const own = typed(item, 'protein_g', '9')

  expect(typed(own, 'quantity', '300')).toMatchObject({
    kcal: '195.1',
    protein_g: '9',
  })
})

const ID = '00000000-0000-4000-8000-000000000001'

beforeEach(() => {
  startFakeApi()
  const saved = { ...rice, id: '00000000-0000-4000-8000-00000000000a' }
  reply(`GET /meals/${ID}`, {
    body: { id: ID, logged_at: '', local_date: '', items: [saved] },
  })
})
afterEach(stopFakeApi)

const input = (number: number, label: string | RegExp) =>
  within(screen.getByRole('group', { name: `Item ${number}` })).getByLabelText(
    label,
  ) as HTMLInputElement
const type = (number: number, label: string | RegExp, value: string) =>
  fireEvent.change(input(number, label), { target: { value } })
const total = () => screen.getByText(/^Draft total:/).textContent

test('editing a saved item scales it and recalculates with no requests', async () => {
  window.location.hash = `#edit/${ID}`
  render(<App />)
  await screen.findByRole('button', { name: 'Save changes' })
  const requests = calls.length

  type(1, 'Quantity', '300')

  expect(input(1, 'Calories (kcal)').value).toBe('390.2')
  expect(total()).toBe('Draft total: 390.2 kcal · P 8.2 g · C 84.4 g · F 0 g')
  type(1, /^Unit/, 'cup')
  expect(input(1, 'Calories (kcal)').value).toBe('195.1')
  expect(screen.getByText(/The unit is different/)).toBeDefined()

  // An added item is not scaled: correcting its quantity keeps its values.
  fireEvent.click(screen.getByRole('button', { name: 'Add another item' }))
  expect(total()).toBe('Draft total: — kcal · P — g · C — g · F — g')
  type(2, 'Quantity', '1')
  type(2, 'Calories (kcal)', '70')
  type(2, 'Quantity', '2')
  expect(input(2, 'Calories (kcal)').value).toBe('70')
  expect(total()).toContain('265.1 kcal · P — g')
  fireEvent.click(screen.getByRole('button', { name: 'Remove item 2' }))
  expect(total()).toContain('195.1 kcal')
  expect(calls).toHaveLength(requests)
})
