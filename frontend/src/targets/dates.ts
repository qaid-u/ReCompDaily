// Plain calendar dates ("2026-01-15"). They are handled as UTC midnight so that
// the phone's own time zone can never move them to another day.
const long = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'UTC',
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})

const asDate = (date: string) => new Date(`${date}T00:00:00Z`)

export const formatDate = (date: string) =>
  long.format(asDate(date)).replace(',', '')

export function addDays(date: string, days: number) {
  const moved = asDate(date)
  moved.setUTCDate(moved.getUTCDate() + days)
  return moved.toISOString().slice(0, 10)
}

/** Whole days from `from` to `to`. */
export const daysBetween = (from: string, to: string) =>
  Math.round((asDate(to).getTime() - asDate(from).getTime()) / 86_400_000)
