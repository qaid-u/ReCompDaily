// Meals from the last three days, one tap to copy into the new draft. It is a
// shortcut only: if it cannot load, nothing is shown and typing works as before.
import { trimDecimal, getDayMeals, getTargets, type Meal } from '../api'
import { addDays, formatDate } from '../targets/dates'
import { useLoad } from '../useLoad'

const SHOWN = 4
const names = (meal: Meal) => meal.items.map((item) => item.name).join(', ')

async function loadRecent() {
  const { today } = await getTargets()
  const days = await Promise.all(
    [0, 1, 2].map((back) => getDayMeals(addDays(today, -back))),
  )
  // Newest first, and each different meal once.
  const newest = days.flatMap((day) => day.meals.toReversed())
  const seen = new Map<string, Meal>()
  for (const meal of newest) {
    const same = JSON.stringify(
      meal.items.map((item) => [
        item.name,
        item.quantity,
        item.unit,
        item.kcal,
      ]),
    )
    if (!seen.has(same)) seen.set(same, meal)
  }
  return [...seen.values()].slice(0, SHOWN)
}

export default function RecentMeals({
  onPick,
}: {
  onPick: (meal: Meal) => void
}) {
  const { state } = useLoad(loadRecent)
  if (state.status !== 'ready') return null
  if (state.data.length === 0) {
    return (
      <p className="card mt-3 text-(--rc-text-muted)">
        Nothing logged in the last three days yet.
      </p>
    )
  }
  return (
    <section aria-labelledby="recent-meals" className="mt-3">
      <h2 id="recent-meals" className="text-lg">
        Eat it again?
      </h2>
      <ul className="swipe-row -mx-4 mt-1 flex snap-x gap-3 px-4 pt-1 pb-2">
        {state.data.map((meal) => (
          <li key={meal.id} className="w-44 shrink-0 snap-start">
            <button
              type="button"
              className="card flex h-full w-full cursor-pointer flex-col py-3 text-left active:scale-[0.97]"
              onClick={() => onPick(meal)}
            >
              <span className="line-clamp-2 font-extrabold break-words">
                {names(meal)}
              </span>
              <span className="mt-auto pt-1 text-sm text-(--rc-text-muted)">
                {trimDecimal(meal.totals.kcal)} kcal ·{' '}
                {formatDate(meal.local_date).slice(0, -5)}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
