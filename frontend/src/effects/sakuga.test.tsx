// How the app is wired to the Sakuga elements, using stand-ins with the same
// public parts. The real drawings need a browser.
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeAll, beforeEach, expect, test } from 'vitest'
import App from '../App'
import {
  noMeals,
  problem,
  reply,
  sent,
  startFakeApi,
  stopFakeApi,
} from '../testing'

const done: string[] = []

beforeAll(() => {
  customElements.define(
    'sakuga-button',
    class extends HTMLElement {
      done() {
        done.push(this.textContent ?? '')
      }
    },
  )
  customElements.define(
    'sakuga-toggle',
    class extends HTMLElement {
      checked = false
    },
  )
})

const amounts = {
  kcal: '1910.00',
  protein_g: '126.00',
  carbs_g: '232.00',
  fat_g: '53.00',
}
const day = { date: '2026-01-15', day_type: 'rest', target: amounts }
const readings = {
  today: '2026-01-15',
  readings: [{ date: '2026-01-15', weight_kg: '70.00', trend_kg: '70.00' }],
}

beforeEach(() => {
  done.length = 0
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  reply('GET /days/2026-01-15', { body: day })
  reply('GET /days/2026-01-15/meals', { body: noMeals })
  reply('GET /weights', { body: readings })
})
afterEach(stopFakeApi)

const element = <E extends Element>(selector: string) =>
  document.querySelector(selector) as unknown as E

async function openWeight() {
  window.location.hash = '#weight'
  render(<App />)
  await screen.findByLabelText('Weight (kg)')
  fireEvent.change(screen.getByLabelText('Weight (kg)'), {
    target: { value: '70' },
  })
  fireEvent.submit(screen.getByLabelText('Weight (kg)').closest('form')!)
}

test('the button lands its check only after a confirmed save', async () => {
  reply('PUT /weights/2026-01-15', { body: readings })

  await openWeight()

  await screen.findByText('✓ Weight saved')
  expect(sent('PUT /weights/2026-01-15')).toEqual({ weight_kg: '70' })
  expect(done).toHaveLength(1)
})

test('a failed save lands no check and keeps what was typed', async () => {
  reply(
    'PUT /weights/2026-01-15',
    problem('validation_error', ['body.weight_kg', 'Too heavy']),
  )

  await openWeight()

  await screen.findByText('Too heavy')
  expect(done).toHaveLength(0)
  expect((screen.getByLabelText('Weight (kg)') as HTMLInputElement).value).toBe(
    '70',
  )
})

test('a day switch that cannot be saved is set back', async () => {
  window.location.hash = '#today'
  render(<App />)
  await screen.findByText('Rest day')
  await act(async () => {}) // lets the switch start listening
  const toggle = element<HTMLElement & { checked: boolean }>('sakuga-toggle')

  // What the element does when a person flips it.
  toggle.checked = true
  fireEvent(toggle, new Event('change', { bubbles: true }))

  await screen.findByText(/Not saved\. Still showing a rest day\./)
  expect(sent('PUT /days/2026-01-15/day-type')).toEqual({ day_type: 'gym' })
  await waitFor(() => expect(toggle.checked).toBe(false))
})
