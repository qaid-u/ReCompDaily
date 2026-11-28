// Every total shown here was worked out by the backend.
import { VALUES, trimDecimal, type DayMeals, type Totals } from '../api'

// Entries belong to days in Malaysia, whatever zone the phone is in.
const time = new Intl.DateTimeFormat('en-MY', {
  timeZone: 'Asia/Kuala_Lumpur',
  hour: 'numeric',
  minute: '2-digit',
})

const SHORT = { kcal: 'kcal', protein_g: 'P', carbs_g: 'C', fat_g: 'F' }

const summary = (amounts: Totals) =>
  VALUES.map((value) =>
    value === 'kcal'
      ? `${trimDecimal(amounts[value])} ${SHORT[value]}`
      : `${SHORT[value]} ${trimDecimal(amounts[value])} g`,
  ).join(' · ')

export default function MealList({ day }: { day: DayMeals }) {
  if (day.meals.length === 0) return <p className="mt-2">No meals yet.</p>
  return (
    <>
      <p className="mt-2 font-semibold">Eaten: {summary(day.totals)}</p>
      <ul className="mt-2 space-y-3">
        {day.meals.map((meal) => {
          const at = time.format(new Date(meal.logged_at))
          return (
            <li
              key={meal.id}
              className="rounded border border-(--rc-border) p-3 break-words"
            >
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-semibold">{at}</h3>
                <a
                  href={`#edit/${meal.id}`}
                  aria-label={`Edit meal at ${at}`}
                  className="button flex items-center justify-center"
                >
                  Edit
                </a>
              </div>
              <p>{summary(meal.totals)}</p>
              <ul className="mt-2 divide-y divide-(--rc-border)">
                {meal.items.map((item) => (
                  <li key={item.id} className="py-2">
                    <p>
                      {item.name}, {trimDecimal(item.quantity)} {item.unit}
                    </p>
                    <p className="text-sm text-(--rc-text-muted)">
                      {summary(item)}
                    </p>
                  </li>
                ))}
              </ul>
            </li>
          )
        })}
      </ul>
    </>
  )
}
