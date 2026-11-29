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

const monthAndYear = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'UTC',
  month: 'long',
  year: 'numeric',
})

// A month is "2026-01".
export const formatMonth = (month: string) =>
  monthAndYear.format(asDate(`${month}-01`))

export function addMonths(month: string, months: number) {
  const moved = asDate(`${month}-01`)
  moved.setUTCMonth(moved.getUTCMonth() + months)
  return moved.toISOString().slice(0, 7)
}

/** The month's dates in weeks from Monday to Sunday. null is another month's day. */
export function monthWeeks(month: string) {
  const first = `${month}-01`
  const blanks = (asDate(first).getUTCDay() + 6) % 7
  const cells: (string | null)[] = Array(blanks).fill(null)
  for (let day = first; day.startsWith(month); day = addDays(day, 1)) {
    cells.push(day)
  }
  while (cells.length % 7) cells.push(null)
  return Array.from({ length: cells.length / 7 }, (_, week) =>
    cells.slice(week * 7, week * 7 + 7),
  )
}

/** Whole days from `from` to `to`. */
export const daysBetween = (from: string, to: string) =>
  Math.round((asDate(to).getTime() - asDate(from).getTime()) / 86_400_000)
