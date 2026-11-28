import { useEffect, useState } from 'react'
import {
  DAY_TYPES,
  getDay,
  getDayMeals,
  getProgress,
  getTargets,
  saveDayType,
  type Day,
  type DayMeals,
  type DayType,
} from '../api'
import MealList from '../entries/MealList'
import Icon from '../icons'
import Confetti from '../progress/Confetti'
import GameCard from '../progress/GameCard'
import { ErrorText, LoadError, Loading, PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import { DAY_LABEL } from './labels'
import TargetCards from './TargetCards'

// The backend says what today is, so the phone's time zone does not matter.
async function loadToday() {
  const { today } = await getTargets()
  // Both or neither: a day is never shown with part of its data missing.
  const [day, meals] = await Promise.all([getDay(today), getDayMeals(today)])
  return { day, meals }
}

export default function Today({ notice }: { notice: string | null }) {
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
      <p role="status" className="font-extrabold text-(--rc-success)">
        {notice}
      </p>
      {/* A short burst for a saved meal. Decoration only: the words are above. */}
      {notice === '✓ Meal saved' && <Confetti />}
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' && (
        <DayCard initial={state.data.day} meals={state.data.meals} />
      )}
    </>
  )
}

function DayCard({ initial, meals }: { initial: Day; meals: DayMeals }) {
  const [day, setDay] = useState(initial)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<'saved' | 'failed' | null>(null)
  // Read apart from the day, so that a failure here never hides the records.
  const progress = useLoad(getProgress)

  // The choice changes only after the server has saved it.
  async function choose(dayType: DayType) {
    setSaving(true)
    setMessage(null)
    try {
      setDay(await saveDayType(day.date, dayType))
      progress.reload() // the comparison is against the other targets now
      setMessage('saved')
    } catch {
      setMessage('failed')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <p className="text-(--rc-text-muted)">{day.date}</p>

      <fieldset className="mt-4" aria-busy={saving}>
        <legend className="font-extrabold">Day type</legend>
        <div className="mt-2 flex gap-1 rounded-full border-2 border-(--rc-border) p-1">
          {DAY_TYPES.map((dayType) => (
            <label
              key={dayType}
              className="flex min-h-11 flex-1 cursor-pointer items-center justify-center gap-2 rounded-full font-bold has-checked:bg-(--rc-accent) has-checked:font-extrabold"
            >
              <input
                type="radio"
                name="day-type"
                className="accent-(--rc-primary)"
                checked={day.day_type === dayType}
                // Not disabled while saving, which would drop keyboard focus.
                onChange={() => {
                  if (!saving) void choose(dayType)
                }}
              />
              {DAY_LABEL[dayType]}
            </label>
          ))}
        </div>
      </fieldset>
      <div role="status" className="mt-2 min-h-6">
        {saving && 'Saving…'}
        {message === 'saved' && '✓ Saved'}
        {message === 'failed' && (
          <ErrorText>
            Not saved. Still showing a {DAY_LABEL[day.day_type].toLowerCase()}{' '}
            day. Try again.
          </ErrorText>
        )}
      </div>

      <a
        href="#add"
        className="button button-primary mt-2 flex items-center justify-center gap-2"
      >
        <Icon name="plus" />
        Add meal
      </a>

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

      <h2 className="mt-6 text-xl">{DAY_LABEL[day.day_type]} day target</h2>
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

      <h2 className="mt-6 text-xl">Meals</h2>
      <MealList day={meals} />
    </>
  )
}
