import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '../App'
import {
  calls,
  noMeals,
  problem,
  reply,
  startFakeApi,
  stopFakeApi,
} from '../testing'

const item = {
  name: 'Roti canai',
  quantity: '2.00',
  unit: 'piece',
  kcal: '600.00',
  protein_g: '10.00',
  carbs_g: '72.00',
  fat_g: '30.00',
  flagged: false,
}

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  reply('GET /days/2026-01-15', {
    body: { date: '2026-01-15', day_type: 'rest', target: null },
  })
  reply('GET /days/2026-01-15/meals', { body: noMeals })
})
afterEach(stopFakeApi)

async function openAdd() {
  window.location.hash = '#add'
  render(<App />)
  await screen.findByRole('button', { name: 'Save meal' })
}
const describe = (text: string) => {
  fireEvent.change(screen.getByLabelText('What did you eat?'), {
    target: { value: text },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Estimate' }))
}
const estimates = () => calls.filter((c) => c.key === 'POST /estimates')

test('an estimate fills the form, flags a mismatch, and saves nothing', async () => {
  reply('POST /estimates', {
    body: { items: [item, { ...item, name: 'Dhal', flagged: true }] },
  })
  await openAdd()

  describe(' roti canai and dhal ')

  await screen.findByRole('group', { name: 'Item 2' })
  expect(estimates().map((c) => c.body)).toEqual([
    { text: 'roti canai and dhal' },
  ])
  expect(screen.getByDisplayValue('Roti canai')).toBeDefined()
  expect(screen.getAllByText(/^Check values:/)).toHaveLength(1)
  expect(calls.some((c) => c.key === 'POST /meals')).toBe(false)
})

test('typing a value clears the flag on that item', async () => {
  reply('POST /estimates', { body: { items: [{ ...item, flagged: true }] } })
  await openAdd()
  describe('roti canai')
  await screen.findByText(/^Check values:/)

  fireEvent.change(screen.getByLabelText('Calories (kcal)'), {
    target: { value: '300' },
  })

  expect(screen.queryByText(/^Check values:/)).toBeNull()
})

test.each([
  'estimate_invalid',
  'estimate_timeout',
  'ai_disabled',
  'ai_cap_reached',
])(
  'a failed estimate (%s) leaves manual entry open and tries once',
  async (code) => {
    reply('POST /estimates', problem(code))
    await openAdd()

    describe('roti canai')

    await screen.findByRole('alert')
    expect(estimates()).toHaveLength(1)
    expect(screen.getByRole('button', { name: 'Save meal' })).toBeDefined()
    expect(screen.getByRole('group', { name: 'Item 1' })).toBeDefined()
  },
)

test('at the cap the message gives the reset time and the text is kept', async () => {
  reply('POST /estimates', problem('ai_cap_reached'))
  await openAdd()

  describe('roti canai')

  await screen.findByText(/reset at midnight, Malaysia time/)
  expect(
    (screen.getByLabelText('What did you eat?') as HTMLTextAreaElement).value,
  ).toBe('roti canai')
})

test('an estimate asks before it replaces what was typed', async () => {
  reply('POST /estimates', { body: { items: [item] } })
  await openAdd()
  fireEvent.change(screen.getByLabelText('Quantity'), {
    target: { value: '9' },
  })

  describe('roti canai')
  await screen.findByText(/Replace the new meal you started/)
  expect((screen.getByLabelText('Quantity') as HTMLInputElement).value).toBe(
    '9',
  )

  fireEvent.click(screen.getByRole('button', { name: 'Replace it' }))
  await waitFor(() =>
    expect((screen.getByLabelText('Quantity') as HTMLInputElement).value).toBe(
      '2',
    ),
  )
})

test('the button waits for some text', async () => {
  await openAdd()
  expect(
    (screen.getByRole('button', { name: 'Estimate' }) as HTMLButtonElement)
      .disabled,
  ).toBe(true)
})

vi.mock('./photo', () => ({
  shrinkPhoto: async () => new Blob(['jpeg'], { type: 'image/jpeg' }),
}))

test('a photo is shrunk, sent as a JPEG, and fills the form', async () => {
  reply('POST /estimates/photo', { body: { items: [item] } })
  await openAdd()

  const file = new File(['raw'], 'meal.heic', { type: 'image/heic' })
  fireEvent.change(screen.getByLabelText('Meal photo'), {
    target: { files: [file] },
  })

  await screen.findByDisplayValue('Roti canai')
  const sent = calls.find((c) => c.key === 'POST /estimates/photo')?.body
  expect((sent as Blob).type).toBe('image/jpeg')
})

test('a rejected photo keeps the page usable and says to type the meal', async () => {
  reply('POST /estimates/photo', problem('photo_invalid'))
  await openAdd()

  fireEvent.change(screen.getByLabelText('Meal photo'), {
    target: { files: [new File(['x'], 'a.jpg', { type: 'image/jpeg' })] },
  })

  expect((await screen.findByRole('alert')).textContent).toMatch(
    /could not be used/,
  )
})
