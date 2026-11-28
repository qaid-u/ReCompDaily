import { useEffect, useState } from 'react'
import {
  DAY_TYPES,
  VALUES,
  getDay,
  getDayMeals,
  getTargets,
  saveDayType,
  trimDecimal,
  type Day,
  type DayMeals,
  type DayType,
} from '../api'
import MealList from '../entries/MealList'
import { ErrorText, LoadError, Loading } from '../ui'
import { useLoad } from '../useLoad'
import { DAY_LABEL, VALUE_LABEL } from './labels'

// The backend says what today is, so the phone's time zone does not matter.
async function loadToday() {
  const { today } = await getTargets()
  // Both or neither: a day is never shown with part of its data missing.
  const [day, meals] = await Promise.all([getDay(today), getDayMeals(today)])
  return { day, meals }
}

export default function Today({ mealSaved }: { mealSaved: boolean }) {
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
      <h1 className="text-2xl font-bold">Today</h1>
      <p role="status" className="text-(--rc-success)">
        {mealSaved && '✓ Meal saved'}
      </p>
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

  // The choice changes only after the server has saved it.
  async function choose(dayType: DayType) {
    setSaving(true)
    setMessage(null)
    try {
      setDay(await saveDayType(day.date, dayType))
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
        <legend className="font-semibold">Day type</legend>
        <div className="mt-2 flex gap-2">
          {DAY_TYPES.map((dayType) => (
            <label
              key={dayType}
              className="button flex flex-1 items-center justify-center gap-2 has-checked:border-2 has-checked:border-(--rc-primary)"
            >
              <input
                type="radio"
                name="day-type"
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

      <h2 className="mt-4 text-lg font-semibold">
        {DAY_LABEL[day.day_type]} day target
      </h2>
      {day.target ? (
        <dl className="mt-2 divide-y divide-(--rc-border)">
          {VALUES.map((value) => (
            <div key={value} className="flex justify-between py-2">
              <dt>{VALUE_LABEL[value]}</dt>
              <dd className="font-semibold">
                {trimDecimal(day.target?.[value] ?? '')}
              </dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="mt-2">
          No targets yet.{' '}
          <a href="#settings" className="inline-block min-h-11 underline">
            Set them in Settings
          </a>
        </p>
      )}

      <h2 className="mt-6 text-lg font-semibold">Meals</h2>
      <a
        href="#add"
        className="button button-primary mt-2 flex items-center justify-center"
      >
        Add meal
      </a>
      <MealList day={meals} />
    </>
  )
}
