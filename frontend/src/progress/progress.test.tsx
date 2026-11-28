import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test } from 'vitest'
import type { Progress } from '../api'
import App from '../App'
import { noMeals, reply, startFakeApi, stopFakeApi } from '../testing'

const amounts = {
  kcal: '1910.00',
  protein_g: '126.00',
  carbs_g: '232.00',
  fat_g: '53.00',
}
const compared = (target: string) => ({
  eaten: '0.00',
  target,
  difference: target,
  status: 'left' as const,
  percent: 0,
})
const progress: Progress = {
  today: '2026-01-15',
  streak: { current: 3, best: 5, logged_today: false },
  xp: 260,
  level: 2,
  level_xp: 60,
  level_size: 200,
  days_logged: 5,
  badges: [
    { id: 'first_meal', earned: true, progress: 1, goal: 1 },
    { id: 'streak_7', earned: false, progress: 5, goal: 7 },
  ],
  comparison: {
    day_type: 'rest',
    values: {
      kcal: compared('1910.00'),
      protein_g: compared('126.00'),
      carbs_g: compared('232.00'),
      fat_g: compared('53.00'),
    },
  },
}

beforeEach(() => {
  startFakeApi()
  reply('GET /targets', { body: { today: '2026-01-15', target: null } })
  reply('GET /days/2026-01-15', {
    body: { date: '2026-01-15', day_type: 'rest', target: amounts },
  })
  reply('GET /days/2026-01-15/meals', { body: noMeals })
})
afterEach(stopFakeApi)

const card = (name: string) => within(screen.getByRole('region', { name }))

test('today shows the streak, the level and what is left', async () => {
  reply('GET /progress', { body: progress })
  render(<App />)

  await screen.findByText('3-day streak. Log today to keep it going.', {
    exact: false,
  })
  expect(screen.getByText('140 XP to level 3')).toBeDefined()
  expect(card('Protein (g)').getByText('126 g left')).toBeDefined()
})

test('a progress failure keeps the day, and can be tried again', async () => {
  render(<App />)

  const retry = await screen.findByRole('button', { name: 'Load them again' })
  expect(screen.getByText('No meals yet.')).toBeDefined()
  expect(screen.queryByText('126 g left')).toBeNull()

  reply('GET /progress', { body: progress })
  fireEvent.click(retry)
  await screen.findByText('Level 2')
})

test('a comparison for other numbers is not shown', async () => {
  const stale = structuredClone(progress)
  stale.comparison!.values.protein_g = compared('999.00')
  reply('GET /progress', { body: stale })
  render(<App />)

  await screen.findByText('Level 2')
  expect(card('Protein (g)').queryByText(/left/)).toBeNull()
})

test('only a badge won since the last read is announced', async () => {
  const won = structuredClone(progress)
  won.badges[1] = { id: 'streak_7', earned: true, progress: 7, goal: 7 }
  reply('GET /progress', { body: progress }, { body: won })
  render(<App />)
  await screen.findByText('Level 2')
  expect(screen.queryByText(/New badge/)).toBeNull()

  fireEvent(document, new Event('visibilitychange'))

  await screen.findByText('New badge: 7-day streak')
  expect(screen.queryByText('New badge: First bite')).toBeNull()
})

test('the progress screen lists badges and the rules', async () => {
  reply('GET /progress', { body: progress })
  window.location.hash = '#progress'
  render(<App />)

  await screen.findByText('Locked: 5 of 7')
  expect(screen.getByText('Earned')).toBeDefined()
  expect(screen.getByText(/counted after the day ends/)).toBeDefined()
})
