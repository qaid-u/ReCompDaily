import { DAY_TYPES, VALUES, trimDecimal, type Target } from '../api'
import { formatDate } from './dates'
import { DAY_LABEL, VALUE_LABEL } from './labels'

export default function TargetSummary({ target }: { target: Target }) {
  return (
    <section aria-labelledby="current-targets" className="mt-4">
      <h3 id="current-targets" className="font-semibold">
        Current targets
      </h3>
      <p className="text-sm text-(--rc-text-muted)">
        Since {formatDate(target.effective_from)}. * marks your override.
      </p>
      <table className="mt-2 w-full text-left">
        <thead>
          <tr>
            <th scope="col">Per day</th>
            {DAY_TYPES.map((day) => (
              <th key={day} scope="col" className="text-right">
                {DAY_LABEL[day]}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {VALUES.map((value) => (
            <tr key={value} className="border-t border-(--rc-border)">
              <th scope="row" className="py-2 font-normal">
                {VALUE_LABEL[value]}
              </th>
              {DAY_TYPES.map((day) => (
                <td key={day} className="text-right">
                  {trimDecimal(target.effective[day][value] ?? '')}
                  {target.overrides[day][value] !== null && (
                    <>
                      <span aria-hidden="true">*</span>
                      <span className="sr-only"> (your override)</span>
                    </>
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2">
        Weekly average: {target.weekly_average_kcal} kcal per day
      </p>
      {target.floor_applied && (
        <p className="mt-2 text-(--rc-warning)">
          <span aria-hidden="true">⚠ </span>
          The calculation reached its minimum calorie level, so your chosen
          fat-loss rate will not be met.
        </p>
      )}
      {target.calculated === null && (
        <p className="mt-2 text-(--rc-warning)">
          <span aria-hidden="true">⚠ </span>
          No target could be calculated from these inputs. Your overrides apply.
        </p>
      )}
    </section>
  )
}
