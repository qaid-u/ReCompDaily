import { useEffect, useRef } from 'react'
import type { ItemField } from '../api'
import { VALUE_LABEL } from '../targets/labels'
import { ErrorText } from '../ui'
import { ITEM_FIELDS, MAX_ITEMS, type Draft } from './useDraft'

const LABEL: Record<ItemField, string> = {
  name: 'Name',
  quantity: 'Quantity',
  unit: 'Unit (for example g, cup or piece)',
  ...VALUE_LABEL,
}
const DECIMAL = (field: ItemField) => field !== 'name' && field !== 'unit'

export default function AddMeal({ draft }: { draft: Draft }) {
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

  return (
    <>
      <h1 className="text-2xl font-bold">Add meal</h1>
      <p className="text-(--rc-text-muted)">
        Not saved yet. It is saved with the time you press Save.
      </p>

      <form
        ref={form}
        noValidate
        className="mt-4 space-y-6"
        onSubmit={(event) => {
          event.preventDefault()
          void draft.save()
        }}
      >
        {items.map((item, index) => (
          <fieldset key={item.key} className="space-y-2">
            <legend className="font-semibold">Item {index + 1}</legend>
            {ITEM_FIELDS.map((field) => {
              const id = `item-${item.key}-${field}`
              const error = failure?.fields[`${index}.${field}`]
              return (
                <div key={field}>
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
              )
            })}
            {items.length > 1 && (
              <button
                type="button"
                className="button"
                disabled={saving}
                onClick={() => draft.removeItem(index)}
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
          {saving ? 'Saving…' : 'Save meal'}
        </button>
      </form>
    </>
  )
}
