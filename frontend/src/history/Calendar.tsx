// The History month view (FR-024): which days have a meal, and which are gym days.
import { useCallback, useState } from 'react'
import { getMonth, type Month } from '../api'
import Icon, { IconText } from '../icons'
import {
  addMonths,
  formatDate,
  formatMonth,
  monthWeeks,
} from '../targets/dates'
import { LoadError, Loading } from '../ui'
import { useLoad } from '../useLoad'

const WEEKDAYS = [
  'Monday',
  'Tuesday',
  'Wednesday',
  'Thursday',
  'Friday',
  'Saturday',
  'Sunday',
]

export default function Calendar({
  today,
  selected,
  version,
}: {
  today: string
  selected: string
  /** A new value reads the markers again. */
  version: string
}) {
  const [open, setOpen] = useState(false)
  const [month, setMonth] = useState(selected.slice(0, 7))

  return (
    <>
      <button
        type="button"
        className="button mt-2"
        aria-expanded={open}
        onClick={() => {
          setMonth(selected.slice(0, 7))
          setOpen(!open)
        }}
      >
        <IconText icon="today">Month view</IconText>
      </button>
      {open && (
        <section aria-label="Month view" className="card mt-3 px-1!">
          <div className="flex items-center justify-between gap-2 px-2">
            <button
              type="button"
              className="button px-2!"
              aria-label="Previous month"
              onClick={() => setMonth(addMonths(month, -1))}
            >
              <Icon name="left" />
            </button>
            <h2 aria-live="polite" className="text-lg">
              {formatMonth(month)}
            </h2>
            <button
              type="button"
              className="button px-2!"
              aria-label="Next month"
              disabled={month >= today.slice(0, 7)}
              onClick={() => setMonth(addMonths(month, 1))}
            >
              <Icon name="right" />
            </button>
          </div>
          {/* Keyed, so that one month's markers are never shown on another. */}
          <Grid
            key={`${month} ${version}`}
            month={month}
            today={today}
            selected={selected}
            onPick={() => setOpen(false)}
          />
        </section>
      )}
    </>
  )
}

function Grid({
  month,
  today,
  selected,
  onPick,
}: {
  month: string
  today: string
  selected: string
  onPick: () => void
}) {
  const load = useCallback(() => getMonth(month), [month])
  const { state, reload } = useLoad(load)
  // No grid until the markers are here: a bare day would read as "no meals".
  if (state.status === 'loading') return <Loading />
  if (state.status === 'error') {
    return (
      <div className="px-2">
        <LoadError onRetry={reload} />
      </div>
    )
  }
  return (
    <Days {...state.data} today={today} selected={selected} onPick={onPick} />
  )
}

function Days({
  month,
  logged,
  gym,
  today,
  selected,
  onPick,
}: Month & { today: string; selected: string; onPick: () => void }) {
  return (
    <>
      <table className="mt-3 w-full table-fixed text-center">
        <caption className="sr-only">{formatMonth(month)}</caption>
        <thead>
          <tr>
            {WEEKDAYS.map((name) => (
              <th key={name} scope="col" abbr={name} className="text-xs">
                {name.slice(0, 2)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {monthWeeks(month).map((week, row) => (
            <tr key={row}>
              {week.map((date, column) => (
                <td key={column} className="p-px">
                  {date && (
                    <Day
                      date={date}
                      logged={logged.includes(date)}
                      gym={gym.includes(date)}
                      today={today}
                      selected={selected}
                      onPick={onPick}
                    />
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 flex flex-wrap justify-center gap-x-4 text-sm">
        <span className="inline-flex items-center gap-1.5">
          <Dot /> Meals logged
        </span>
        <span className="inline-flex items-center gap-1.5">
          <Icon name="dumbbell" size={14} /> Gym day
        </span>
      </p>
    </>
  )
}

const Dot = () => (
  <span aria-hidden="true" className="size-2 rounded-full bg-(--rc-primary)" />
)

function Day({
  date,
  logged,
  gym,
  today,
  selected,
  onPick,
}: {
  date: string
  logged: boolean
  gym: boolean
  today: string
  selected: string
  onPick: () => void
}) {
  const number = Number(date.slice(8))
  const shape = 'flex min-h-11 flex-col items-center justify-center rounded-xl'
  if (date > today) {
    return <span className={`${shape} opacity-40`}>{number}</span>
  }
  const label = [
    formatDate(date),
    date === today && 'today',
    logged && 'meals logged',
    gym && 'gym day',
  ]
    .filter(Boolean)
    .join(', ')
  return (
    <a
      href={`#history/${date}`}
      aria-label={label}
      aria-current={date === selected ? 'date' : undefined}
      // The chosen day may already be the one shown, which changes no address.
      onClick={onPick}
      className={`${shape} border-2 font-bold aria-[current=date]:bg-(--rc-accent) ${date === today ? 'border-(--rc-border)' : 'border-transparent'}`}
    >
      {number}
      <span className="flex h-3.5 items-center gap-0.5">
        {logged && <Dot />}
        {gym && <Icon name="dumbbell" size={14} />}
      </span>
    </a>
  )
}
