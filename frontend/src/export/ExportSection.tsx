// The owner's copy of the records (FR-019). A file is offered only once all of it
// has arrived and its record counts match (AC-035).
import { useEffect, useRef, useState } from 'react'
import { getExport, type ExportCounts } from '../api'
import { ErrorText } from '../ui'

type State =
  | { status: 'idle' | 'preparing' | 'failed' }
  | { status: 'ready'; url: string; name: string; counts: ExportCounts }

const count = (n: number, one: string) => `${n} ${one}${n === 1 ? '' : 's'}`

const summary = (counts: ExportCounts) =>
  [
    count(counts.meals, 'meal'),
    count(counts.meal_items, 'item'),
    count(counts.target_sets, 'target set'),
    count(counts.day_settings, 'day type'),
  ].join(', ')

export default function ExportSection() {
  const [state, setState] = useState<State>({ status: 'idle' })
  const url = useRef<string | null>(null)
  const here = useRef(false)

  // The file is held in memory only while this screen is open.
  useEffect(() => {
    here.current = true
    return () => {
      here.current = false
      if (url.current) URL.revokeObjectURL(url.current)
      url.current = null
    }
  }, [])

  async function prepare() {
    if (url.current) URL.revokeObjectURL(url.current)
    url.current = null
    setState({ status: 'preparing' })
    try {
      const file = await getExport()
      if (!here.current) return
      const blob = new Blob([file.text], { type: 'application/json' })
      url.current = URL.createObjectURL(blob)
      const { name, counts } = file
      setState({ status: 'ready', url: url.current, name, counts })
    } catch {
      setState({ status: 'failed' })
    }
  }

  const preparing = state.status === 'preparing'
  return (
    <section aria-labelledby="export" className="mt-8 space-y-2">
      <h2 id="export" className="text-lg font-semibold">
        Export your data
      </h2>
      <p>
        One JSON file with every meal, including removed ones, your target
        history and your day types.
      </p>
      <p>
        The file holds health data and is not encrypted, so keep it private. The
        app cannot import or restore it.
      </p>
      <button
        type="button"
        className="button"
        // Not disabled while preparing, which would drop keyboard focus.
        aria-disabled={preparing}
        onClick={() => {
          if (!preparing) void prepare()
        }}
      >
        {preparing
          ? 'Preparing…'
          : state.status === 'failed'
            ? 'Retry'
            : 'Prepare export'}
      </button>
      <div role="status">
        {state.status === 'ready' && (
          <p>
            File ready: {summary(state.counts)}. It holds your data as it was
            when prepared.
          </p>
        )}
        {state.status === 'failed' && (
          <ErrorText>Could not prepare the export. No file was made.</ErrorText>
        )}
      </div>
      {state.status === 'ready' && (
        <a
          href={state.url}
          download={state.name}
          className="button button-primary flex items-center justify-center"
        >
          Download file
        </a>
      )}
    </section>
  )
}
