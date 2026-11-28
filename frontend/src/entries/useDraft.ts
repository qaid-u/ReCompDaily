// The entry being typed. It lives above the screens, so that switching screens
// loses neither the draft nor a save that is still running. A reload does.
import { useState } from 'react'
import {
  ApiError,
  ITEM_TEXT,
  VALUES,
  createMeal,
  type Item,
  type ItemField,
} from '../api'

export const MAX_ITEMS = 20
export const ITEM_FIELDS: ItemField[] = [...ITEM_TEXT, ...VALUES]

export type DraftItem = Item & { key: number }
export type Failure = {
  fields: Record<string, string>
  general: string[]
}

let lastKey = 0
const emptyItem = (): DraftItem => ({
  key: ++lastKey,
  name: '',
  quantity: '',
  unit: '',
  kcal: '',
  protein_g: '',
  carbs_g: '',
  fat_g: '',
})

// The ID is made with the draft: a save sent twice then stores one entry.
const emptyDraft = () => ({ id: crypto.randomUUID(), items: [emptyItem()] })

/** Empty fields are left out, so the backend says that they are required. */
const filled = (item: DraftItem): Partial<Item> =>
  Object.fromEntries(
    ITEM_FIELDS.flatMap((field) => {
      const text = item[field].trim()
      return text ? [[field, text]] : []
    }),
  )

function toFailure(error: unknown): Failure {
  const failure: Failure = { fields: {}, general: [] }
  if (!(error instanceof ApiError) || error.errors.length === 0) {
    failure.general.push(
      'Could not confirm the save. Your input is kept. Press Save to try again; this will not make a second copy.',
    )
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

export function useDraft(onSaved: () => void) {
  const [draft, setDraft] = useState(emptyDraft)
  const [saving, setSaving] = useState(false)
  const [failure, setFailure] = useState<Failure | null>(null)

  // The draft cannot change during a save: success replaces it.
  function change(index: number, field: ItemField, value: string) {
    if (saving) return
    setDraft((current) => ({
      ...current,
      items: current.items.map((item, at) =>
        at === index ? { ...item, [field]: value } : item,
      ),
    }))
  }

  // Errors point at item numbers, so they are dropped when the numbers move.
  function setItems(items: DraftItem[]) {
    if (saving) return
    setFailure(null)
    setDraft((current) => ({ ...current, items }))
  }

  async function save() {
    if (saving) return
    setSaving(true)
    setFailure(null)
    try {
      await createMeal({ id: draft.id, items: draft.items.map(filled) })
      setDraft(emptyDraft())
      onSaved()
    } catch (error) {
      if (error instanceof ApiError && error.code === 'meal_id_reused') {
        // An earlier try did save. A new ID lets the owner choose to save again.
        setDraft((current) => ({ ...current, id: crypto.randomUUID() }))
        setFailure({
          fields: {},
          general: [
            'An earlier try already saved this entry as it was then. Check Today first. Pressing Save again adds what is here as another entry.',
          ],
        })
      } else {
        // A failed save is never retried by itself.
        setFailure(toFailure(error))
      }
    } finally {
      setSaving(false)
    }
  }

  return {
    items: draft.items,
    saving,
    failure,
    change,
    save,
    addItem: () => {
      if (draft.items.length < MAX_ITEMS)
        setItems([...draft.items, emptyItem()])
    },
    removeItem: (index: number) => {
      if (draft.items.length > 1)
        setItems(draft.items.filter((_, at) => at !== index))
    },
  }
}

export type Draft = ReturnType<typeof useDraft>
