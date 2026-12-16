import {
  useCallback,
  useLayoutEffect,
  useState,
  useSyncExternalStore,
} from 'react'
import type { Meal } from './api'
import { Toaster, type Message } from './effects/feedback'
import Guide from './guide/Guide'
import History from './history/History'
import AddMeal from './entries/AddMeal'
import ReplaceDraft from './entries/ReplaceDraft'
import { mealTime } from './entries/summary'
import { BusyBar, OfflineBanner } from './Status'
import WeightScreen from './weight/WeightScreen'
import EditMeal, { type Hold } from './entries/EditMeal'
import Unconfirmed, { type Note } from './entries/Unconfirmed'
import { useDraft } from './entries/useDraft'
import Icon from './icons'
import ProgressScreen from './progress/ProgressScreen'
import Settings from './targets/Settings'
import Today from './targets/Today'

// The bottom bar. Progress is opened from the streak on Today.
const TABS = [
  { hash: '#today', label: 'Today', icon: 'today' },
  { hash: '#history', label: 'History', icon: 'history' },
  { hash: '#add', label: 'Add', icon: 'plus' },
  { hash: '#weight', label: 'Weight', icon: 'weight' },
  { hash: '#settings', label: 'Settings', icon: 'settings' },
] as const
const SCREENS = ['#today', '#history', '#weight', '#progress', '#settings']

const ADD = /^#add(?:\/(\d{4}-\d{2}-\d{2}))?$/
const EDIT = /^#edit\/([0-9a-f-]{36})$/
const HISTORY = /^#history(?:\/(\d{4}-\d{2}-\d{2}))?$/
const NOTICE = {
  saved: 'Meal saved',
  updated: 'Changes saved',
  removed: 'Meal removed',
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
  const past = HISTORY.exec(hash)
  const current = past ? '#history' : SCREENS.includes(hash) ? hash : '#today'
  const add = ADD.exec(hash)
  const adding = add !== null
  const editing = EDIT.exec(hash)?.[1]
  // A new screen starts at its top, not where the last one was scrolled to.
  useLayoutEffect(() => {
    document.documentElement.scrollTop = 0
  }, [hash])
  const lit = adding ? '#add' : editing ? null : current
  const [notice, setNotice] = useState<Message | null>(null)
  // Counts finished writes, so that Today, if already open, reads its data again.
  const [writes, setWrites] = useState(0)
  function finished(what: keyof typeof NOTICE) {
    setNotice({ text: NOTICE[what], at: Date.now() })
    setWrites((count) => count + 1)
  }
  // The past day the draft is for, kept while the owner is on other screens.
  const [addDay, setAddDay] = useState<string>()
  if (add && addDay !== add[1]) setAddDay(add[1])
  const draft = useDraft(() => {
    // Only from the form: a save that ends later must not move the owner.
    if (ADD.test(window.location.hash)) {
      window.location.hash = addDay ? `#history/${addDay}` : '#today'
    }
    finished('saved')
  }, addDay)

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
  // The list the owner was last on, which an edit goes back to.
  const [list, setList] = useState('#today')
  const onList =
    !adding && !editing && (current === '#today' || current === '#history')
  const here = current === '#today' ? '#today' : hash
  if (onList && list !== here) setList(here)
  const back = {
    href: list,
    label: list.startsWith('#history') ? 'History' : 'Today',
  }

  /** Done with a meal's form. An owner who is elsewhere is not moved. */
  function close(id: string) {
    if (window.location.hash === `#edit/${id}`) window.location.hash = list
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
    notes.push({
      href: addDay ? `#add/${addDay}` : '#add',
      text: 'Not saved: your new meal.',
    })
  }

  // The message is dropped once the owner moves on from the lists.
  if (notice && !onList) setNotice(null)

  // A meal waiting for the owner to agree that it replaces what they typed.
  const [asking, setAsking] = useState<{ meal: Meal; on: string } | null>(null)
  function copy(meal: Meal) {
    setAsking(null)
    draft.fill(meal.items)
    window.location.hash = '#add'
  }
  function repeat(meal: Meal) {
    // A save that is running or unconfirmed is never replaced.
    if (draft.saving || draft.unsaved) window.location.hash = '#add'
    else if (draft.dirty) setAsking({ meal, on: hash })
    else copy(meal)
  }
  if (asking && asking.on !== hash) setAsking(null)

  function screen() {
    if (adding) return <AddMeal draft={draft} day={add[1]} onRepeat={repeat} />
    if (editing) return null // its form is below
    if (current === '#settings') return <Settings />
    if (current === '#progress') return <ProgressScreen />
    if (current === '#weight') return <WeightScreen />
    if (past) {
      return (
        <History key={`${hash} ${writes}`} date={past[1]} onRepeat={repeat} />
      )
    }
    return <Today key={writes} onRepeat={repeat} />
  }

  return (
    <div className="mx-auto max-w-md">
      <BusyBar />
      <Guide />
      <main className="px-4 pt-[max(1rem,env(safe-area-inset-top))] pb-28">
        <OfflineBanner />
        <Unconfirmed notes={notes} />
        <Toaster message={notice} />
        {asking && (
          <ReplaceDraft
            at={mealTime(asking.meal.logged_at)}
            onReplace={() => copy(asking.meal)}
            onKeep={() => setAsking(null)}
          />
        )}
        <div
          key={past ? '#history' : adding ? '#add' : current}
          className="screen-in"
        >
          {screen()}
        </div>
        {forms.map((id) => (
          <div key={id} hidden={id !== editing} className="screen-in">
            <EditMeal
              id={id}
              back={back}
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
        className="bottom-nav fixed inset-x-0 bottom-0 z-10 mx-auto flex max-w-md gap-1 border-t-2 border-(--rc-border) bg-(--rc-surface) px-2 pt-2 pb-[max(0.5rem,env(safe-area-inset-bottom))]"
      >
        {TABS.map((link) => (
          <a
            key={link.hash}
            href={link.hash}
            aria-current={link.hash === lit ? 'page' : undefined}
            className={`nav-link ${link.hash === '#add' ? 'nav-add' : ''}`}
          >
            {link.hash === '#add' ? (
              <span>
                <Icon name={link.icon} />
              </span>
            ) : (
              <Icon name={link.icon} />
            )}
            {link.label}
          </a>
        ))}
      </nav>
    </div>
  )
}
