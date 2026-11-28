// Today's values. What is eaten and the target come from the day's own data. The
// difference and the bar come from the backend's comparison, when it matches them.
import { IconText } from '../icons'
import {
  VALUES,
  trimDecimal,
  type Amounts,
  type Comparison,
  type Totals,
  type Value,
} from '../api'
import { VALUE_LABEL } from './labels'

type Props = {
  eaten: Totals
  target: Amounts
  comparison: Comparison | null
}

const VALUE_ICON = {
  kcal: 'flame',
  protein_g: 'protein',
  carbs_g: 'carbs',
  fat_g: 'fat',
} as const

/** Calories first and large; the three macros share one card, to fit a phone. */
export default function TargetCards(props: Props) {
  return (
    <div className="mt-2 grid gap-3">
      <Meter {...props} value="kcal" />
      <div className="card divide-y-2 divide-(--rc-surface-alt) py-1">
        {VALUES.filter((value) => value !== 'kcal').map((value) => (
          <Meter key={value} {...props} value={value} />
        ))}
      </div>
    </div>
  )
}

function Meter({ eaten, target, comparison, value }: Props & { value: Value }) {
  const big = value === 'kcal'
  const unit = big ? 'kcal' : 'g'
  const goal = target[value] ?? ''
  const compared = comparison?.values[value]
  // Never a bar or a difference for other numbers than the ones shown.
  const match =
    compared?.eaten === eaten[value] && compared.target === goal
      ? compared
      : null
  return (
    <section
      aria-label={VALUE_LABEL[value]}
      className={big ? 'hero-card' : 'py-2'}
    >
      <div className="flex items-baseline justify-between gap-2">
        <h3>
          <IconText icon={VALUE_ICON[value]} size={18}>
            {VALUE_LABEL[value]}
          </IconText>
        </h3>
        {match && (
          <p className="text-sm font-bold">
            {match.status === 'on_target'
              ? 'On target'
              : `${trimDecimal(match.difference)} ${unit} ${match.status}`}
          </p>
        )}
      </div>
      <p className="flex flex-wrap items-baseline gap-x-1.5">
        <strong
          className={`tabular-nums ${big ? 'text-[40px] leading-tight' : 'text-xl'}`}
        >
          {trimDecimal(eaten[value])}
        </strong>
        <span className="text-(--rc-text-muted)">
          of <span className="font-extrabold">{trimDecimal(goal)}</span> {unit}
        </span>
      </p>
      {match && (
        <div className={`meter ${big ? 'mt-1' : 'h-3!'}`} aria-hidden="true">
          <span style={{ width: `${match.percent}%` }} />
        </div>
      )}
    </section>
  )
}
