import { getTargets } from '../api'
import ExportSection from '../export/ExportSection'
import { LoadError, Loading } from '../ui'
import { useLoad } from '../useLoad'
import TargetsForm from './TargetsForm'

export default function Settings() {
  const { state, reload } = useLoad(getTargets)

  return (
    <>
      <h1 className="text-2xl font-bold">Settings</h1>
      <h2 className="mt-2 text-lg font-semibold">Daily targets</h2>
      {/* "Who it is not for" in docs/TARGETS.md, shown beside the form. */}
      <aside className="mt-2 rounded border border-(--rc-border) bg-(--rc-surface-alt) p-3 text-sm">
        <p>These are starting estimates, not medical advice.</p>
        <p className="mt-2">
          Not for anyone under 19, pregnant or breastfeeding, or with a current
          or past eating disorder. Ask a health professional if you have a
          medical condition or are underweight.
        </p>
      </aside>
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' && <TargetsForm initial={state.data.target} />}
      {/* Shown even if the targets cannot be loaded. */}
      <ExportSection />
    </>
  )
}
