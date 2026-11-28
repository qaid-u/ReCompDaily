import { useEffect, useState } from 'react'
import {
  getDay,
  getDayMeals,
  getProgress,
  getTargets,
  type Day,
  type DayMeals,
  type Meal,
} from '../api'
import MealList from '../entries/MealList'
import Button from '../effects/Button'
import { useSakuga } from '../effects/loader'
import Icon, { IconText } from '../icons'
import GameCard from '../progress/GameCard'
import { LoadError, Loading, PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import DayTypeControl from './DayTypeControl'
import { formatDate } from './dates'
import { DAY_LABEL } from './labels'
import TargetCards from './TargetCards'

// The backend says what today is, so the phone's time zone does not matter.
async function loadToday() {
  const { today } = await getTargets()
  // Both or neither: a day is never shown with part of its data missing.
  const [day, meals] = await Promise.all([getDay(today), getDayMeals(today)])
  return { day, meals }
}

export default function Today({
  onRepeat,
}: {
  onRepeat: (meal: Meal) => void
}) {
  const { state, reload } = useLoad(loadToday)

  // A page left open may now show another day, or a change made on the other phone.
  useEffect(() => {
    const refresh = () => {
      if (document.visibilityState === 'visible') reload()
    }
    document.addEventListener('visibilitychange', refresh)
    return () => document.removeEventListener('visibilitychange', refresh)
  }, [reload])

  return (
    <>
      <PageTitle icon="today">Today</PageTitle>
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' && (
        <DayCard
          initial={state.data.day}
          meals={state.data.meals}
          onRepeat={onRepeat}
        />
      )}
    </>
  )
}

function AddMealAction() {
  if (useSakuga('button')) {
    return (
      <div className="mt-3">
        <Button variant="primary" onClick={() => (location.hash = '#add')}>
          <IconText icon="plus">Add meal</IconText>
        </Button>
      </div>
    )
  }
  return (
    <a
      href="#add"
      className="button button-primary mt-3 flex items-center justify-center gap-2"
    >
      <Icon name="plus" />
      Add meal
    </a>
  )
}

function DayCard({
  initial,
  meals,
  onRepeat,
}: {
  initial: Day
  meals: DayMeals
  onRepeat: (meal: Meal) => void
}) {
  const [day, setDay] = useState(initial)
  // Read apart from the day, so that a failure here never hides the records.
  const progress = useLoad(getProgress)

  return (
    <>
      <p className="text-(--rc-text-muted)">{formatDate(day.date)}</p>

      <AddMealAction />

      <DayTypeControl
        day={day}
        onSaved={(saved) => {
          setDay(saved)
          progress.reload() // the comparison is against the other targets now
        }}
      />

      <h2 className="mt-2 text-xl">{DAY_LABEL[day.day_type]} day target</h2>
      {day.target ? (
        <TargetCards
          eaten={meals.totals}
          target={day.target}
          comparison={
            progress.state.status === 'ready'
              ? progress.state.data.comparison
              : null
          }
        />
      ) : (
        <p className="mt-2">
          No targets yet.{' '}
          <a href="#settings" className="inline-block min-h-11 underline">
            Set them in Settings
          </a>
        </p>
      )}

      {progress.state.status === 'ready' && (
        <GameCard progress={progress.state.data} />
      )}
      {progress.state.status === 'error' && (
        <p className="mt-3">
          Streak and badges could not load.{' '}
          <button
            type="button"
            className="min-h-11 underline"
            onClick={progress.reload}
          >
            Load them again
          </button>
        </p>
      )}

      <h2 className="mt-6 text-xl">
        <IconText icon="meal">Meals</IconText>
      </h2>
      <MealList day={meals} onRepeat={onRepeat} />
    </>
  )
}
