import { useCallback, useState, useSyncExternalStore } from 'react'
import AddMeal from './entries/AddMeal'
import EditMeal, { type Hold } from './entries/EditMeal'
import Unconfirmed, { type Note } from './entries/Unconfirmed'
import { useDraft } from './entries/useDraft'
import Settings from './targets/Settings'
import Today from './targets/Today'

// Only the screens that exist. The others join the navigation as they are built.
const SCREENS = [
  { hash: '#today', label: 'Today' },
  { hash: '#settings', label: 'Settings' },
]

const EDIT = /^#edit\/([0-9a-f-]{36})$/
const NOTICE = {
  saved: '✓ Meal saved',
  updated: '✓ Changes saved',
  removed: '✓ Meal removed',
}
const UNCONFIRMED = {
  'not-saved': (at: string) => `Not saved: your changes to the ${at} meal.`,
  'not-removed': (at: string) => `Removal not confirmed: the ${at} meal.`,
}

function onHashChange(changed: () => void) {
  window.addEventListener('hashchange', changed)
  return () => window.removeEventListener('hashchange', changed)
}

export default function App() {
  const hash = useSyncExternalStore(onHashChange, () => window.location.hash)
  const current = hash === '#settings' ? '#settings' : '#today'
  const adding = hash === '#add'
  const editing = EDIT.exec(hash)?.[1]
  const [notice, setNotice] = useState<keyof typeof NOTICE | null>(null)
  // Counts finished writes, so that Today, if already open, reads its data again.
  const [writes, setWrites] = useState(0)
  function finished(what: keyof typeof NOTICE) {
    setNotice(what)
    setWrites((count) => count + 1)
  }
  const draft = useDraft(() => {
    // Only from the form: a save that ends later must not move the owner.
    if (window.location.hash === '#add') window.location.hash = '#today'
    finished('saved')
  })

  // Edit forms that stay alive, hidden, while the owner is on other screens.
  const [held, setHeld] = useState<Record<string, Hold>>({})
  const hold = useCallback((id: string, next: Hold | null) => {
    setHeld((all) => {
      if (all[id]?.status === next?.status) return all
      const changed = { ...all }
      if (next) changed[id] = next
      else delete changed[id]
      return changed
    })
  }, [])
  /** Done with a meal's form. An owner who is elsewhere is not moved. */
  function close(id: string) {
    if (window.location.hash === `#edit/${id}`) window.location.hash = '#today'
    hold(id, null)
  }
  // Sorted, so that a form never moves in the page, which would drop its focus.
  const forms = [...new Set([...Object.keys(held), editing ?? ''])]
    .filter(Boolean)
    .sort()

  const notes: Note[] = Object.entries(held).flatMap(([id, { status, at }]) =>
    status !== 'pending' && id !== editing
      ? [{ href: `#edit/${id}`, text: UNCONFIRMED[status](at) }]
      : [],
  )
  if (draft.unsaved && !draft.saving && !adding) {
    notes.push({ href: '#add', text: 'Not saved: your new meal.' })
  }

  // The message is dropped once the owner moves on from Today.
  if (notice && (adding || editing || current === '#settings')) setNotice(null)

  function screen() {
    if (current === '#settings') return <Settings />
    if (adding) return <AddMeal draft={draft} />
    if (editing) return null // its form is below
    return <Today key={writes} notice={notice && NOTICE[notice]} />
  }

  return (
    <div className="mx-auto max-w-md">
      <main className="p-4 pb-24">
        <p className="text-sm text-(--rc-text-muted)">ReComp</p>
        <Unconfirmed notes={notes} />
        {screen()}
        {forms.map((id) => (
          <div key={id} hidden={id !== editing}>
            <EditMeal
              id={id}
              onHold={hold}
              onChanged={(meal, what) => {
                close(meal)
                finished(what)
              }}
              onDiscard={close}
            />
          </div>
        ))}
      </main>
      <nav
        aria-label="Main"
        className="fixed inset-x-0 bottom-0 flex border-t border-(--rc-border) bg-(--rc-surface) pb-[env(safe-area-inset-bottom)]"
      >
        {SCREENS.map((link) => (
          <a
            key={link.hash}
            href={link.hash}
            aria-current={link.hash === current ? 'page' : undefined}
            className="flex min-h-14 flex-1 items-center justify-center aria-[current=page]:font-bold aria-[current=page]:text-(--rc-primary) aria-[current=page]:underline"
          >
            {link.label}
          </a>
        ))}
      </nav>
    </div>
  )
}
