// The item fields shared by the Add and Edit screens.
import { IconText } from '../icons'
import { Fragment, useEffect, useRef } from 'react'
import type { ItemField } from '../api'
import Button, { ImplicitSubmit } from '../effects/Button'
import { TextField } from '../effects/feedback'
import { useOnline } from '../online'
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
// One tap instead of typing. Any other unit can still be typed.
const UNITS = ['g', 'ml', 'serving', 'plate', 'cup', 'piece']

/** The keyboard's Enter moves to the next field; only the last one saves. */
function nextField(event: React.KeyboardEvent<HTMLFormElement>) {
  const at = event.target as HTMLElement
  if (event.key !== 'Enter' || !at.matches('input, sakuga-input')) return
  const fields = [
    ...event.currentTarget.querySelectorAll<HTMLElement>(
      'input[data-item-field], sakuga-input',
    ),
  ]
  const next = fields[fields.indexOf(at) + 1]
  if (!next || fields.indexOf(at) < 0) return
  event.preventDefault()
  event.stopPropagation()
  next.focus()
}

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
  const online = useOnline()
  const form = useRef<HTMLFormElement>(null)
  const summary = useRef<HTMLDivElement>(null)

  // `general` is new for each failed save and kept while errors are typed away.
  const general = failure?.general
  useEffect(() => {
    if (!general) return
    const invalid = form.current?.querySelector<HTMLElement>(
      '[aria-invalid="true"]',
    )
    ;(general.length > 0 ? summary.current : invalid)?.focus()
  }, [general])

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
      className="mt-3 space-y-4"
      // Capture, so that this runs before a field passes Enter on to the form.
      onKeyDownCapture={nextField}
      onSubmit={(event) => {
        event.preventDefault()
        if (online) void draft.save()
      }}
    >
      <ImplicitSubmit disabled={saving || !online} />
      {items.map((item, index) => (
        <fieldset
          key={item.id}
          tabIndex={-1}
          className="card grid min-w-0 grid-cols-2 gap-3 max-[340px]:grid-cols-1"
        >
          <legend className="col-span-full float-left w-full font-extrabold">
            Item {index + 1}
          </legend>
          {item.flagged && (
            <p role="status" className="col-span-full font-bold">
              Check values: the calories do not match the protein, carbs and
              fat.
            </p>
          )}
          {ITEM_FIELDS.map((field) => {
            const id = `item-${item.id}-${field}`
            const error = failure?.fields[`${index}.${field}`]
            return (
              <Fragment key={field}>
                <div
                  className={`flex min-w-0 flex-col justify-end ${field === 'name' ? 'col-span-full' : ''}`}
                >
                  <label htmlFor={id}>{LABEL[field]}</label>
                  {field === 'name' ? (
                    <TextField
                      id={id}
                      label={LABEL[field]}
                      value={item[field]}
                      disabled={saving}
                      invalid={!!error}
                      onChange={(value) => draft.change(index, field, value)}
                    />
                  ) : (
                    <input
                      id={id}
                      data-item-field
                      enterKeyHint={
                        index === items.length - 1 && field === 'fat_g'
                          ? 'done'
                          : 'next'
                      }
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
                  )}
                  {error && <ErrorText id={`${id}-error`}>{error}</ErrorText>}
                </div>
                {field === 'unit' && (
                  <div
                    role="toolbar"
                    aria-label={`Common units for item ${index + 1}`}
                    className="swipe-row col-span-full -my-1 flex gap-2 py-1"
                  >
                    {UNITS.map((unit) => (
                      <button
                        key={unit}
                        type="button"
                        className="min-h-11 min-w-11 shrink-0 cursor-pointer rounded-full border-2 border-(--rc-border) px-3 text-sm font-bold aria-pressed:bg-(--rc-accent)"
                        aria-pressed={item.unit === unit}
                        disabled={saving}
                        onClick={() => draft.change(index, 'unit', unit)}
                      >
                        {unit}
                      </button>
                    ))}
                  </div>
                )}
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
              <IconText icon="trash">Remove item {index + 1}</IconText>
            </button>
          )}
        </fieldset>
      ))}

      <Button
        disabled={saving || items.length >= MAX_ITEMS}
        onClick={draft.addItem}
      >
        <IconText icon="plus">Add another item</IconText>
      </Button>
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
      {/* The running total and Save stay in reach however long the form is. */}
      <div className="save-bar">
        <p className="mb-1 text-sm font-extrabold">
          Draft total: {totalsLine(draftTotals(items))}
        </p>
        <Button variant="primary" type="submit" disabled={saving || !online}>
          <IconText icon="check">{saving ? 'Saving…' : saveLabel}</IconText>
        </Button>
      </div>
      {draft.unsaved && !saving && (
        <div className="space-y-1">
          <Button
            onClick={() => {
              focusNext.current = 0
              onDiscard()
            }}
          >
            <IconText icon="close">Discard changes</IconText>
          </Button>
          <p className="text-sm text-(--rc-text-muted)">
            Discarding does not undo a save that already reached the app.
          </p>
        </div>
      )}
    </form>
  )
}
