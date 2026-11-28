import { useState, useSyncExternalStore } from 'react'
import AddMeal from './entries/AddMeal'
import { useDraft } from './entries/useDraft'
import Settings from './targets/Settings'
import Today from './targets/Today'

// Only the screens that exist. The others join the navigation as they are built.
const SCREENS = [
  { hash: '#today', label: 'Today' },
  { hash: '#settings', label: 'Settings' },
]

function onHashChange(changed: () => void) {
  window.addEventListener('hashchange', changed)
  return () => window.removeEventListener('hashchange', changed)
}

export default function App() {
  const hash = useSyncExternalStore(onHashChange, () => window.location.hash)
  const current = hash === '#settings' ? '#settings' : '#today'
  const adding = hash === '#add'
  const [mealSaved, setMealSaved] = useState(false)
  const draft = useDraft(() => {
    // Only from the form: a save that ends later must not move the owner.
    if (window.location.hash === '#add') window.location.hash = '#today'
    setMealSaved(true)
  })
  // The message is dropped once the owner moves on from Today.
  if (mealSaved && (adding || current === '#settings')) setMealSaved(false)

  function content() {
    if (current === '#settings') return <Settings />
    if (adding) return <AddMeal draft={draft} />
    return <Today mealSaved={mealSaved} />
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
