// Every total shown here was worked out by the backend.
import { IconText } from '../icons'
import { useState } from 'react'
import { rateMeal, trimDecimal, type DayMeals, type Meal } from '../api'
import { Rating } from '../effects/feedback'
import { useOnline } from '../online'
import { ErrorText } from '../ui'
import { mealTime, summary } from './summary'

export default function MealList({
  day,
  onRepeat,
}: {
  day: DayMeals
  onRepeat: (meal: Meal) => void
}) {
  if (day.meals.length === 0) return <p className="mt-2">No meals yet.</p>
  return (
    <>
      <p className="mt-2 font-semibold">Eaten: {summary(day.totals)}</p>
      <ul className="mt-2 space-y-3">
        {day.meals.map((meal) => {
          const at = mealTime(meal.logged_at)
          return (
            <li key={meal.id} className="card break-words">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-semibold whitespace-nowrap">
                  <IconText icon="clock">{at}</IconText>
                </h3>
                <div className="meal-actions flex gap-2">
                  <button
                    type="button"
                    className="button"
                    aria-label={`Repeat meal at ${at}`}
                    onClick={() => onRepeat(meal)}
                  >
                    <IconText icon="repeat">Repeat</IconText>
                  </button>
                  <a
                    href={`#edit/${meal.id}`}
                    aria-label={`Edit meal at ${at}`}
                    className="button flex items-center justify-center"
                  >
                    <IconText icon="edit">Edit</IconText>
                  </a>
                </div>
              </div>
              <p>{summary(meal.totals)}</p>
              <ul className="mt-2 divide-y divide-(--rc-accent)">
                {meal.items.map((item) => (
                  <li key={item.id} className="py-1.5">
                    <p>
                      {item.name}, {trimDecimal(item.quantity)} {item.unit}
                    </p>
                    <p className="text-sm text-(--rc-text-muted)">
                      {summary(item)}
                    </p>
                  </li>
                ))}
              </ul>
              <MealRating meal={meal} at={at} />
            </li>
          )
        })}
      </ul>
    </>
  )
}

// The owner's own stars. They earn no XP and change no total.
function MealRating({ meal, at }: { meal: Meal; at: string }) {
  const [stars, setStars] = useState(meal.rating ?? 0)
  const [state, setState] = useState<'idle' | 'saving' | 'saved' | 'failed'>(
    'idle',
  )
  const [, setRefused] = useState(0)
  const online = useOnline()

  async function rate(next: number) {
    if (state === 'saving') {
      setRefused((count) => count + 1) // a new render puts the stars back
      return
    }
    const before = stars
    setStars(next)
    setState('saving')
    try {
      await rateMeal(meal.id, next || null)
      setState('saved')
    } catch {
      setStars(before)
      setState('failed')
    }
  }

  return (
    <div className="mt-2">
      <p className="text-sm font-bold" aria-hidden="true">
        <IconText icon="star" size={16}>
          How was this meal?
        </IconText>
      </p>
      <Rating
        label={`Rate the meal at ${at}`}
        value={stars}
        disabled={!online}
        onChange={(next) => void rate(next)}
      />
      <div role="status" className="min-h-5 text-sm">
        {state === 'saving' && 'Saving rating…'}
        {state === 'saved' && '✓ Rating saved'}
        {state === 'failed' && (
          <ErrorText>Rating not saved. Try again.</ErrorText>
        )}
      </div>
    </div>
  )
}
