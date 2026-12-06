// The owner's copy of the records (FR-019). A file is offered only once all of it
// has arrived and its record counts match (AC-035).
import { IconText } from '../icons'
import { useEffect, useRef, useState } from 'react'
import { getExport, type ExportCounts } from '../api'
import Button, { type ButtonElement } from '../effects/Button'
import { LoadingBar } from '../effects/feedback'
import { useSakuga } from '../effects/loader'
import { ErrorText } from '../ui'

type File = { url: string; name: string; counts: ExportCounts }
type State =
  | { status: 'idle' | 'failed' }
  /** `file` is set once it is whole, while the bar runs to the end. */
  | { status: 'preparing'; done: number; file?: File }
  | ({ status: 'ready' } & File)

const count = (n: number, one: string) => `${n} ${one}${n === 1 ? '' : 's'}`

const summary = (counts: ExportCounts) =>
  [
    count(counts.meals, 'meal'),
    count(counts.meal_items, 'item'),
    count(counts.target_sets, 'target set'),
    count(counts.day_settings, 'day type'),
    count(counts.weights, 'weight'),
    count(counts.saved_foods, 'saved food'),
  ].join(', ')

export default function ExportSection() {
  const [state, setState] = useState<State>({ status: 'idle' })
  const url = useRef<string | null>(null)
  const here = useRef(false)
  const button = useRef<ButtonElement>(null)
  const animated = useSakuga('progress')

  function offer(file: File) {
    setState({ status: 'ready', ...file })
    button.current?.done?.() // only now that there is a whole file
  }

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
    setState({ status: 'preparing', done: 0 })
    try {
      const file = await getExport((done) => {
        // The bar reaches the end only once the file has passed its checks.
        if (here.current && done < 1) {
          setState({ status: 'preparing', done })
        }
      })
      if (!here.current) return
      const blob = new Blob([file.text], { type: 'application/json' })
      url.current = URL.createObjectURL(blob)
      const { name, counts } = file
      const made = { url: url.current, name, counts }
      if (animated) setState({ status: 'preparing', done: 1, file: made })
      else offer(made)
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
        history, your day types, your weights and your saved foods.
      </p>
      <p>
        The file holds health data and is not encrypted, so keep it private. The
        app cannot import or restore it.
      </p>
      <Button
        ref={button}
        variant="primary"
        // Not disabled while preparing, which would drop keyboard focus.
        onClick={() => {
          if (!preparing) void prepare()
        }}
      >
        <IconText icon={state.status === 'failed' ? 'repeat' : 'sparkles'}>
          {preparing
            ? 'Preparing…'
            : state.status === 'failed'
              ? 'Retry'
              : 'Prepare export'}
        </IconText>
      </Button>
      {state.status === 'preparing' && (
        <LoadingBar
          label="Preparing your export"
          progress={state.done}
          onDone={() => {
            if (state.file) offer(state.file)
          }}
        />
      )}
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
          <IconText icon="download">Download file</IconText>
        </a>
      )}
    </section>
  )
}
