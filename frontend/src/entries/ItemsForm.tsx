// The item fields shared by the Add and Edit screens.
import { Fragment, useEffect, useRef } from 'react'
import type { ItemField } from '../api'
import { VALUE_LABEL } from '../targets/labels'
import { ErrorText } from '../ui'
import { draftTotals, type DraftItem } from './draftMath'
import { summary as totalsLine } from './summary'
import { ITEM_FIELDS, MAX_ITEMS, type Draft } from './useDraft'

const LABEL: Record<ItemField, string> = {
  name: 'Name',
  quantity: 'Quantity',
  unit: 'Unit (for example g, cup or piece)',
  ...VALUE_LABEL,
}
const DECIMAL = (field: ItemField) => field !== 'name' && field !== 'unit'

const scalingNote = (item: DraftItem) =>
  item.unit.trim() === item.loaded?.unit
    ? 'Changing the quantity scales the calories and macros. Typing one of them stops this.'
    : 'The unit is different, so the calories and macros are as saved. Check them.'

export default function ItemsForm({
  draft,
  saveLabel,
  onRemoveLast,
  onDiscard,
}: {
  draft: Draft
  saveLabel: string
  /** Given for a saved entry: its last item cannot be removed on its own. */
  onRemoveLast?: () => void
  /** Offered once a save has failed. */
  onDiscard: () => void
}) {
  const { items, saving, failure } = draft
  const form = useRef<HTMLFormElement>(null)
  const summary = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!failure) return
    const invalid = form.current?.querySelector<HTMLElement>(
      '[aria-invalid="true"]',
    )
    ;(failure.general.length > 0 ? summary.current : invalid)?.focus()
  }, [failure])

  // When the focused button goes with its item, focus moves to the item now there.
  const focusNext = useRef<number | null>(null)
  useEffect(() => {
    const at = focusNext.current
    if (at === null) return
    focusNext.current = null
    form.current
      ?.querySelectorAll('fieldset')
      [Math.min(at, items.length - 1)]?.focus()
  }, [items])

  return (
    <form
      ref={form}
      noValidate
      className="mt-4 space-y-6"
      onSubmit={(event) => {
        event.preventDefault()
        void draft.save()
      }}
    >
      <p className="rounded-2xl border-3 border-(--rc-border) bg-(--rc-accent) p-3 font-extrabold">
        Draft total: {totalsLine(draftTotals(items))}
      </p>
      {items.map((item, index) => (
        <fieldset
          key={item.id}
          tabIndex={-1}
          className="card grid min-w-0 grid-cols-2 gap-3 max-[340px]:grid-cols-1"
        >
          <legend className="col-span-full float-left w-full font-extrabold">
            Item {index + 1}
          </legend>
          {ITEM_FIELDS.map((field) => {
            const id = `item-${item.id}-${field}`
            const error = failure?.fields[`${index}.${field}`]
            return (
              <Fragment key={field}>
                <div
                  className={`flex min-w-0 flex-col justify-end ${field === 'name' ? 'col-span-full' : ''}`}
                >
                  <label htmlFor={id}>{LABEL[field]}</label>
                  <input
                    id={id}
                    className="field"
                    inputMode={DECIMAL(field) ? 'decimal' : 'text'}
                    autoComplete="off"
                    readOnly={saving}
                    value={item[field]}
                    aria-invalid={error ? true : undefined}
                    aria-describedby={error ? `${id}-error` : undefined}
                    onChange={(event) =>
                      draft.change(index, field, event.target.value)
                    }
                  />
                  {error && <ErrorText id={`${id}-error`}>{error}</ErrorText>}
                </div>
                {field === 'unit' && item.loaded && (
                  <p
                    role="status"
                    className="col-span-full text-sm text-(--rc-text-muted)"
                  >
                    {scalingNote(item)}
                  </p>
                )}
              </Fragment>
            )
          })}
          {(items.length > 1 || onRemoveLast) && (
            <button
              type="button"
              className="button col-span-full"
              disabled={saving}
              onClick={() => {
                if (items.length === 1) return onRemoveLast?.()
                focusNext.current = index
                draft.removeItem(index)
              }}
            >
              Remove item {index + 1}
            </button>
          )}
        </fieldset>
      ))}

      <button
        type="button"
        className="button w-full"
        disabled={saving || items.length >= MAX_ITEMS}
        onClick={draft.addItem}
      >
        Add another item
      </button>
      {items.length >= MAX_ITEMS && (
        <p>An entry can have up to {MAX_ITEMS} items.</p>
      )}

      {failure && (
        <div ref={summary} role="alert" tabIndex={-1}>
          <ErrorText>Not saved.</ErrorText>
          {failure.general.map((message) => (
            <p key={message}>{message}</p>
          ))}
          {Object.keys(failure.fields).length > 0 && (
            <p>Check the marked fields.</p>
          )}
        </div>
      )}
      <button
        type="submit"
        className="button button-primary w-full"
        disabled={saving}
      >
        {saving ? 'Saving…' : saveLabel}
      </button>
      {draft.unsaved && !saving && (
        <div className="space-y-1">
          <button
            type="button"
            className="button w-full"
            onClick={() => {
              focusNext.current = 0
              onDiscard()
            }}
          >
            Discard changes
          </button>
          <p className="text-sm text-(--rc-text-muted)">
            Discarding does not undo a save that already reached the app.
          </p>
        </div>
      )}
    </form>
  )
}
