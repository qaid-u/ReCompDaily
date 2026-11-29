// AC-043 and AC-044: the History month view.
import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test } from 'vitest'
import App from '../App'
import { addMonths, monthWeeks } from '../targets/dates'
import { calls, noMeals, reply, startFakeApi, stopFakeApi } from '../testing'

const day = (date: string, dayType = 'rest') => ({
  body: { date, day_type: dayType, target: null },
})
const month = (name: string, logged: string[] = [], gym: string[] = []) => ({
  body: { month: name, logged, gym },
})

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  for (const date of ['2026-01-14', '2026-01-02']) {
    reply(`GET /days/${date}`, day(date))
    reply(`GET /days/${date}/meals`, { body: noMeals })
  }
})
afterEach(stopFakeApi)

async function openMonthView() {
  window.location.hash = '#history'
  render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Month view' }))
}
const view = () => within(screen.getByRole('region', { name: 'Month view' }))
const asked = (key: string) => calls.filter((call) => call.key === key).length

test('weeks run from Monday, and months from first to last day', () => {
  const february = monthWeeks('2024-02') // a leap year; 1 Feb is a Thursday
  expect(february[0]).toEqual([
    null,
    null,
    null,
    '2024-02-01',
    '2024-02-02',
    '2024-02-03',
    '2024-02-04',
  ])
  expect(february.flat().filter(Boolean).at(-1)).toBe('2024-02-29')
  expect(february.every((week) => week.length === 7)).toBe(true)
  // 1 Nov 2026 is a Sunday: the last column of the first week.
  expect(monthWeeks('2026-11')[0][6]).toBe('2026-11-01')
  expect(addMonths('2026-01', -1)).toBe('2025-12')
  expect(addMonths('2025-12', 1)).toBe('2026-01')
})

test('days are marked, and choosing one opens it', async () => {
  reply(
    'GET /calendar/2026-01',
    month('2026-01', ['2026-01-02', '2026-01-14'], ['2026-01-02']),
  )
  await openMonthView()
  expect(asked('GET /calendar/2026-01')).toBe(1)

  const marked = await view().findByRole('link', {
    name: 'Fri 2 Jan 2026, meals logged, gym day',
  })
  expect(
    view()
      .getByRole('link', { name: 'Wed 14 Jan 2026, meals logged' })
      .getAttribute('aria-current'),
  ).toBe('date')
  expect(view().getByRole('link', { name: 'Thu 15 Jan 2026, today' }))
  // The future cannot be chosen.
  expect(view().queryByRole('link', { name: /16 Jan 2026/ })).toBeNull()
  expect(view().getByRole('button', { name: 'Next month' })).toHaveProperty(
    'disabled',
    true,
  )

  fireEvent.click(marked)
  await screen.findByRole('heading', { name: 'Fri 2 Jan 2026' })
  expect(screen.queryByRole('region', { name: 'Month view' })).toBeNull()
})

test('choosing the day already shown closes the month view', async () => {
  window.location.hash = '#history/2026-01-14'
  reply('GET /calendar/2026-01', month('2026-01'))
  render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Month view' }))

  fireEvent.click(await view().findByRole('link', { name: /14 Jan/ }))

  expect(screen.queryByRole('region', { name: 'Month view' })).toBeNull()
})

test('another month is read, and the chosen day stays', async () => {
  reply('GET /calendar/2026-01', month('2026-01'))
  reply('GET /calendar/2025-12', month('2025-12', ['2025-12-31']))
  await openMonthView()

  fireEvent.click(view().getByRole('button', { name: 'Previous month' }))

  await view().findByRole('link', { name: 'Wed 31 Dec 2025, meals logged' })
  expect(view().getByRole('heading', { name: 'December 2025' }))
  expect(screen.getByRole('heading', { name: 'Wed 14 Jan 2026' }))
})

test('a failed month shows no days, keeps History, and can be retried', async () => {
  await openMonthView()

  const retry = await view().findByRole('button', { name: 'Retry' })
  expect(view().queryByRole('table')).toBeNull()
  expect(screen.getByRole('heading', { name: 'Wed 14 Jan 2026' }))

  reply('GET /calendar/2026-01', month('2026-01'))
  fireEvent.click(retry)
  await view().findByRole('table')
})

test('a changed day type reads the markers again', async () => {
  reply(
    'GET /calendar/2026-01',
    month('2026-01'),
    month('2026-01', [], ['2026-01-14']),
  )
  reply('PUT /days/2026-01-14/day-type', day('2026-01-14', 'gym'))
  await openMonthView()
  await view().findByRole('link', { name: 'Wed 14 Jan 2026' })

  fireEvent.click(screen.getByRole('radio', { name: 'Gym' }))

  await view().findByRole('link', { name: 'Wed 14 Jan 2026, gym day' })
})
