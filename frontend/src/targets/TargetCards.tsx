// Today's values. What is eaten and the target come from the day's own data. The
// difference and the bar come from the backend's comparison, when it matches them.
import {
  VALUES,
  trimDecimal,
  type Amounts,
  type Comparison,
  type Totals,
} from '../api'
import { VALUE_LABEL } from './labels'

export default function TargetCards({
  eaten,
  target,
  comparison,
}: {
  eaten: Totals
  target: Amounts
  comparison: Comparison | null
}) {
  return (
    <div className="mt-3 grid gap-3">
      {VALUES.map((value) => {
        const unit = value === 'kcal' ? 'kcal' : 'g'
        const goal = target[value] ?? ''
        const compared = comparison?.values[value]
        // Never a bar or a difference for other numbers than the ones shown.
        const match =
          compared?.eaten === eaten[value] && compared.target === goal
            ? compared
            : null
        return (
          <section
            key={value}
            aria-label={VALUE_LABEL[value]}
            className={value === 'kcal' ? 'hero-card' : 'card'}
          >
            <h3>{VALUE_LABEL[value]}</h3>
            <p className="flex flex-wrap items-baseline justify-between gap-x-2">
              <strong
                className={`tabular-nums ${value === 'kcal' ? 'text-[32px]' : 'text-2xl'}`}
              >
                {trimDecimal(eaten[value])}
              </strong>
              <span>
                of <span className="font-extrabold">{trimDecimal(goal)}</span>{' '}
                {unit}
              </span>
            </p>
            {match && (
              <>
                <div className="meter mt-1" aria-hidden="true">
                  <span style={{ width: `${match.percent}%` }} />
                </div>
                <p className="mt-1 font-semibold">
                  {match.status === 'on_target'
                    ? 'On target'
                    : `${trimDecimal(match.difference)} ${unit} ${match.status}`}
                </p>
              </>
            )}
          </section>
        )
      })}
    </div>
  )
}
