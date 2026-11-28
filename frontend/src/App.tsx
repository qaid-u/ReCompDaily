import { useState, useSyncExternalStore } from 'react'
import AddMeal from './entries/AddMeal'
import EditMeal from './entries/EditMeal'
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
  // One ID per finished write. A screen already open then reads its data again.
  const [written, setWritten] = useState<string[]>([])
  function finished(what: keyof typeof NOTICE, id: string) {
    setNotice(what)
    setWritten((earlier) => [...earlier, id])
  }
  const draft = useDraft(() => {
    // Only from the form: a save that ends later must not move the owner.
    if (window.location.hash === '#add') window.location.hash = '#today'
    finished('saved', '')
  })
  // The message is dropped once the owner moves on from Today.
  if (notice && (adding || editing || current === '#settings')) setNotice(null)

  function content() {
    if (current === '#settings') return <Settings />
    if (adding) return <AddMeal draft={draft} />
    if (editing) {
      return (
        <EditMeal
          key={`${editing} ${written.filter((id) => id === editing).length}`}
          id={editing}
          onChanged={(what, move) => {
            if (move) window.location.hash = '#today'
            finished(what, editing)
          }}
        />
      )
    }
    return <Today key={written.length} notice={notice && NOTICE[notice]} />
  }

  return (
    <div className="mx-auto max-w-md">
      <main className="p-4 pb-24">
        <p className="text-sm text-(--rc-text-muted)">ReComp</p>
        {content()}
      </main>
      <nav
        aria-label="Main"
        className="fixed inset-x-0 bottom-0 flex border-t border-(--rc-border) bg-(--rc-surface) pb-[env(safe-area-inset-bottom)]"
      >
        {SCREENS.map((screen) => (
          <a
            key={screen.hash}
            href={screen.hash}
            aria-current={screen.hash === current ? 'page' : undefined}
            className="flex min-h-14 flex-1 items-center justify-center aria-[current=page]:font-bold aria-[current=page]:text-(--rc-primary) aria-[current=page]:underline"
          >
            {screen.label}
          </a>
        ))}
      </nav>
    </div>
  )
}
