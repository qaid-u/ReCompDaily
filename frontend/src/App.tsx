import { useSyncExternalStore } from 'react'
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

  return (
    <div className="mx-auto max-w-md">
      <main className="p-4 pb-24">
        <p className="text-sm text-(--rc-text-muted)">ReComp</p>
        {current === '#settings' ? <Settings /> : <Today />}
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
