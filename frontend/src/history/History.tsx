// A past day: its type, totals, targets and meals (FR-017). Meals can be added,
// edited, removed or repeated.
import Icon, { IconText } from '../icons'
import { useCallback, useState } from 'react'
import {
  getDay,
  getDayMeals,
  getTargets,
  type Day,
  type DayMeals,
  type Meal,
} from '../api'
import MealList from '../entries/MealList'
import { addDays, formatDate } from '../targets/dates'
import DayTypeControl from '../targets/DayTypeControl'
import { DAY_LABEL } from '../targets/labels'
import TargetCards from '../targets/TargetCards'
import { LoadError, Loading, PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import Calendar from './Calendar'

const open = (date: string) => {
  location.hash = `#history/${date}`
}

export default function History({
  date,
  onRepeat,
}: {
  /** From the address. Without one, yesterday is shown. Must not change. */
  date: string | undefined
  onRepeat: (meal: Meal) => void
}) {
  const load = useCallback(async () => {
    const { today } = await getTargets()
    const wanted = date ?? addDays(today, -1)
    // A date in the future is not history.
    const shown = wanted > today ? today : wanted
    const [day, meals] = await Promise.all([getDay(shown), getDayMeals(shown)])
    return { today, day, meals, refused: wanted !== shown }
  }, [date])
  const { state, reload } = useLoad(load)

  return (
    <>
      <PageTitle icon="history">History</PageTitle>
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' && (
        <PastDay {...state.data} onRepeat={onRepeat} />
      )}
    </>
  )
}

function PastDay({
  today,
  day: initial,
  meals,
  refused,
  onRepeat,
}: {
  today: string
  day: Day
  meals: DayMeals
  refused: boolean
  onRepeat: (meal: Meal) => void
}) {
  const [day, setDay] = useState(initial)
  return (
    <>
      {refused && (
        <p className="mt-2 text-(--rc-warning)">
          <span aria-hidden="true">⚠ </span>
          Future dates have no history. Showing today.
        </p>
      )}
      <div className="mt-3 flex items-center gap-2">
        <button
          type="button"
          className="button min-h-13 text-2xl not-italic"
          aria-label="Previous day"
          onClick={() => open(addDays(day.date, -1))}
        >
          <Icon name="left" />
        </button>
        <input
          type="date"
          aria-label="Date"
          className="field flex-1"
          max={today}
          value={day.date}
          onChange={(event) => {
            const picked = event.target.value
            if (picked && picked <= today) open(picked)
          }}
        />
        <button
          type="button"
          className="button min-h-13 text-2xl not-italic"
          aria-label="Next day"
          disabled={day.date >= today}
          onClick={() => open(addDays(day.date, 1))}
        >
          <Icon name="right" />
        </button>
      </div>
      <Calendar today={today} selected={day.date} version={day.day_type} />

      <h2 className="mt-4 text-xl">{formatDate(day.date)}</h2>
      <DayTypeControl day={day} onSaved={setDay} />

      <h2 className="mt-2 text-xl">{DAY_LABEL[day.day_type]} day target</h2>
      {day.target ? (
        <TargetCards
          eaten={meals.totals}
          target={day.target}
          comparison={null}
        />
      ) : (
        <p className="mt-2">No target for this date.</p>
      )}

      <h2 className="mt-6 text-xl">
        <IconText icon="meal">Meals</IconText>
      </h2>
      {day.date < today && (
        <a
          className="button button-primary mt-3 flex items-center justify-center gap-2"
          href={`#add/${day.date}`}
        >
          <Icon name="plus" />
          Add meal to this day
        </a>
      )}
      <MealList day={meals} onRepeat={onRepeat} />
    </>
  )
}
