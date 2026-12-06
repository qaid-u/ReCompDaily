// How much of today's AI allowance is used, and the tokens spent. Read-only; if it cannot
// load, nothing is shown and estimating works as before.
import { getAiUsage } from '../api'
import { useLoad } from '../useLoad'

const count = (n: number) => n.toLocaleString('en')

/** Mounted again (by `key`) after each estimate, so the bar follows the call just made. */
export default function AiUsageMeter() {
  const { state } = useLoad(getAiUsage)
  if (state.status !== 'ready' || state.data.limit === 0) return null
  const { today, limit } = state.data
  const left = Math.max(limit - today, 0)
  const tokens = (a: number, b: number) => count(a + b)
  return (
    <div className="space-y-1" aria-label="AI usage">
      <p className="text-sm font-extrabold">
        AI estimates today: {today} of {limit} used ({left} left)
      </p>
      <div
        className="meter"
        role="meter"
        aria-label="AI estimates used today"
        aria-valuemin={0}
        aria-valuemax={limit}
        aria-valuenow={Math.min(today, limit)}
      >
        <span style={{ width: `${Math.min((today / limit) * 100, 100)}%` }} />
      </div>
      <p className="text-sm text-(--rc-text-muted)">
        Tokens:{' '}
        {tokens(state.data.tokens_in_today, state.data.tokens_out_today)} today
        · {tokens(state.data.tokens_in_total, state.data.tokens_out_total)} in
        total. Resets at midnight, Malaysia time.
      </p>
    </div>
  )
}
