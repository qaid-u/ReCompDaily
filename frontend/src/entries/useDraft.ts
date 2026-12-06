// Items being typed. The draft of a new entry lives above the screens, so that
// switching screens loses neither it nor a save that is still running. A reload does.
import { useState } from 'react'
import {
  ApiError,
  ITEM_TEXT,
  VALUES,
  createMeal,
  trimDecimal,
  type Item,
  type ItemField,
} from '../api'
import { typed, type DraftItem } from './draftMath'

export const MAX_ITEMS = 20
export const ITEM_FIELDS: ItemField[] = [...ITEM_TEXT, ...VALUES]

export type Failure = {
  fields: Record<string, string>
  general: string[]
}

// The browser makes the ID of each new item, as it does for a new entry.
const emptyItem = (): DraftItem => ({
  id: crypto.randomUUID(),
  name: '',
  quantity: '',
  unit: '',
  kcal: '',
  protein_g: '',
  carbs_g: '',
  fat_g: '',
})

/** Empty fields are left out, so the backend says that they are required. */
export const filled = (item: DraftItem): Partial<Item> =>
  Object.fromEntries(
    ITEM_FIELDS.flatMap((field) => {
      const text = item[field].trim()
      return text ? [[field, text]] : []
    }),
  )

/** `otherwise` explains a failure that names no field. */
function toFailure(error: unknown, otherwise: () => string): Failure {
  const failure: Failure = { fields: {}, general: [] }
  if (!(error instanceof ApiError) || error.errors.length === 0) {
    failure.general.push(otherwise())
    return failure
  }
  for (const { field, message } of error.errors) {
    const text = message.replace(/^Value error, /, '')
    const match = /^body\.items\.(\d+)\.(\w+)$/.exec(field)
    if (match) failure.fields[`${match[1]}.${match[2]}`] = text
    else failure.general.push(text)
  }
  return failure
}

const sameItems = (a: DraftItem[], b: DraftItem[]) =>
  a.length === b.length &&
  a.every(
    (item, at) =>
      item.id === b[at].id &&
      ITEM_FIELDS.every((field) => item[field] === b[at][field]),
  )

/** A list of items and the state of the save that sends it. */
export function useItems(start: () => DraftItem[]) {
  const [items, setItems] = useState(start)
  const [initial, setInitial] = useState(items)
  // A try got no clear refusal, so it may have been stored.
  const [doubt, setDoubt] = useState(false)
  const [saving, setSaving] = useState(false)
  const [failure, setFailure] = useState<Failure | null>(null)
  // A save was tried and not confirmed. Unlike `failure`, this lasts until a save
  // succeeds or the list is reset, so that what was typed is not dropped unnoticed.
  const [unsaved, setUnsaved] = useState(false)

  // The list cannot change during a save: success replaces it or leaves it.
  function change(index: number, field: ItemField, value: string) {
    if (saving) return
    setItems((current) =>
      current.map((item, at) =>
        at === index ? typed(item, field, value) : item,
      ),
    )
    // `general` keeps its identity, so that typing does not move the focus.
    setFailure((current) => {
      if (!current) return current
      const fields = { ...current.fields }
      delete fields[`${index}.${field}`]
      return { ...current, fields }
    })
  }

  // Errors point at item numbers, so they are dropped when the numbers move.
  function moveItems(next: DraftItem[]) {
    if (saving) return
    setFailure(null)
    setItems(next)
  }

  async function save(
    send: () => Promise<void>,
    explain: (error: unknown) => string,
  ) {
    if (saving) return
    setSaving(true)
    setFailure(null)
    try {
      await send()
      setUnsaved(false)
      setDoubt(false)
    } catch (error) {
      // A failed save is never retried by itself.
      setUnsaved(true)
      if (!(error instanceof ApiError) || error.errors.length === 0) {
        setDoubt(true)
      }
      setFailure(toFailure(error, () => explain(error)))
    } finally {
      setSaving(false)
    }
  }

  return {
    items,
    saving,
    failure,
    // A refused save of what is already saved leaves nothing to keep.
    unsaved: unsaved && (doubt || !sameItems(items, initial)),
    change,
    save,
    /** Replaces the whole list, as a new draft. */
    replace: (next: DraftItem[]) => {
      setItems(next)
      setInitial(next)
      setFailure(null)
      setUnsaved(false)
      setDoubt(false)
    },
    /** Back to one empty item, with nothing left unsaved. */
    reset: () => {
      const next = [emptyItem()]
      setItems(next)
      setInitial(next)
      setFailure(null)
      setUnsaved(false)
      setDoubt(false)
    },
    addItem: () => {
      if (items.length < MAX_ITEMS) moveItems([...items, emptyItem()])
    },
    removeItem: (index: number) => {
      if (items.length > 1) moveItems(items.filter((_, at) => at !== index))
    },
  }
}

/** `day`: the past date being added to, if any. */
export function useDraft(onSaved: () => void, day?: string) {
  // The ID is made with the draft: a save sent twice then stores one entry.
  const [id, setId] = useState(() => crypto.randomUUID())
  const list = useItems(() => [emptyItem()])

  const save = () =>
    list.save(
      async () => {
        await createMeal({ id, items: list.items.map(filled), day })
        setId(crypto.randomUUID())
        list.reset()
        onSaved()
      },
      (error) => {
        if (error instanceof ApiError && error.code === 'meal_id_reused') {
          // An earlier try did save. A new ID lets the owner choose to save again.
          setId(crypto.randomUUID())
          return 'An earlier try already saved this entry as it was then. Check Today first. Pressing Save again adds what is here as another entry.'
        }
        return 'Could not confirm the save. Your input is kept. Press Save to try again; this will not make a second copy.'
      },
    )

  function discard() {
    if (list.saving) return
    setId(crypto.randomUUID()) // what is typed next is another entry
    list.reset()
  }

  /** True once anything has been typed. */
  const dirty =
    list.items.length > 1 ||
    list.items.some((item) => ITEM_FIELDS.some((field) => item[field] !== ''))

  /** A copy of an earlier meal's items. Nothing is saved until Save. */
  function fill(from: (Item & { flagged?: boolean })[]) {
    if (list.saving || list.unsaved) return
    setId(crypto.randomUUID())
    list.replace(
      from.map((source) => {
        const item = emptyItem()
        for (const field of ITEM_FIELDS) {
          item[field] =
            field === 'name' || field === 'unit'
              ? source[field]
              : trimDecimal(source[field])
        }
        if (source.flagged) item.flagged = true
        return item
      }),
    )
  }

  return { ...list, save, discard, dirty, fill }
}

export type Draft = Omit<
  ReturnType<typeof useItems>,
  'save' | 'reset' | 'replace'
> & {
  save: () => Promise<void>
}
