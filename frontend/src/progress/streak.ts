import type { Progress } from '../api'

export const days = (n: number) => `${n} ${n === 1 ? 'day' : 'days'}`

export function streakText({ streak }: Progress) {
  if (streak.current === 0) return 'Log a meal to start a streak.'
  return streak.logged_today
    ? `${streak.current}-day streak`
    : `${streak.current}-day streak. Log today to keep it going.`
}
