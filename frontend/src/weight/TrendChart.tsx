// A picture of the readings and the backend's 7-day averages. Numbers are made
// from the decimal text only to place marks; every figure shown as text is the
// backend's own. The table below the chart carries the same data.
import { trimDecimal, type Weight } from '../api'
import { daysBetween, formatDate } from '../targets/dates'

const WIDTH = 320
const HEIGHT = 170
const EDGE = { left: 44, right: 12, top: 12, bottom: 28 }

export default function TrendChart({ readings }: { readings: Weight[] }) {
  const first = readings[0]
  const last = readings[readings.length - 1]
  const values = readings.flatMap((r) => [+r.weight_kg, +r.trend_kg])
  const low = Math.floor(Math.min(...values) - 0.5)
  const high = Math.ceil(Math.max(...values) + 0.5)
  // Placed by date, so that days without a reading show as gaps.
  const span = Math.max(1, daysBetween(first.date, last.date))
  const x = (date: string) =>
    EDGE.left +
    (daysBetween(first.date, date) / span) * (WIDTH - EDGE.left - EDGE.right)
  const y = (value: number) =>
    EDGE.top +
    ((high - value) / (high - low)) * (HEIGHT - EDGE.top - EDGE.bottom)

  return (
    <svg
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      className="mt-3 w-full"
      role="img"
      aria-label={`Weight from ${formatDate(first.date)} to ${formatDate(last.date)}. The table below lists every reading.`}
    >
      {[low, (low + high) / 2, high].map((mark) => (
        <g key={mark}>
          <line
            x1={EDGE.left}
            x2={WIDTH - EDGE.right}
            y1={y(mark)}
            y2={y(mark)}
            stroke="var(--rc-accent)"
          />
          <text
            x={EDGE.left - 6}
            y={y(mark) + 4}
            textAnchor="end"
            fontSize="11"
            fill="var(--rc-text-muted)"
          >
            {mark} kg
          </text>
        </g>
      ))}
      <polyline
        points={readings.map((r) => `${x(r.date)},${y(+r.trend_kg)}`).join(' ')}
        fill="none"
        stroke="var(--rc-primary)"
        strokeWidth="3"
        strokeLinejoin="round"
      />
      {readings.map((r) => (
        <circle
          key={r.date}
          cx={x(r.date)}
          cy={y(+r.weight_kg)}
          r="4.5"
          fill="var(--rc-accent)"
          stroke="var(--rc-primary)"
          strokeWidth="2"
        >
          <title>{`${formatDate(r.date)}: ${trimDecimal(r.weight_kg)} kg`}</title>
        </circle>
      ))}
      <text
        x={EDGE.left}
        y={HEIGHT - 8}
        fontSize="11"
        fill="var(--rc-text-muted)"
      >
        {formatDate(first.date)}
      </text>
      {last.date !== first.date && (
        <text
          x={WIDTH - EDGE.right}
          y={HEIGHT - 8}
          fontSize="11"
          textAnchor="end"
          fill="var(--rc-text-muted)"
        >
          {formatDate(last.date)}
        </text>
      )}
    </svg>
  )
}
