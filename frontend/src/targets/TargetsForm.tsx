import { useEffect, useRef, useState } from 'react'
import {
  ApiError,
  DAY_TYPES,
  VALUES,
  saveTargets,
  trimDecimal,
  type Target,
} from '../api'
import { ErrorText } from '../ui'
import {
  INPUT_FIELDS,
  initialValues,
  overrideName,
  placeErrors,
  toSave,
} from './fields'
import { DAY_LABEL, VALUE_LABEL } from './labels'
import TargetSummary from './TargetSummary'

type Failure = { fields: Record<string, string>; general: string[] }

function toFailure(error: unknown, values: Record<string, string>): Failure {
  if (!(error instanceof ApiError) || error.errors.length === 0) {
    return {
      fields: {},
      general: ['Check that the app is running, then try again.'],
    }
  }
  const placed = placeErrors(error.errors, values)
  if (error.code === 'override_required') {
    placed.general.unshift(
      'No target can be calculated from these inputs. Fill in all eight overrides.',
    )
  }
  return placed
}

export default function TargetsForm({ initial }: { initial: Target | null }) {
  const [target, setTarget] = useState(initial)
  const [values, setValues] = useState(() => initialValues(initial))
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [failure, setFailure] = useState<Failure | null>(null)
  const form = useRef<HTMLFormElement>(null)
  const summary = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!failure) return
    const invalid = form.current?.querySelector<HTMLElement>(
      '[aria-invalid="true"]',
    )
    // A message about the whole form comes first, then the first marked field.
    ;(failure.general.length > 0 ? summary.current : invalid)?.focus()
  }, [failure])

  function change(name: string, value: string) {
    // The reply replaces the form, so an edit made during a save would be lost.
    // readOnly does not cover radios and selects.
    if (saving) return
    setValues((current) => ({ ...current, [name]: value }))
    setSaved(false)
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (saving) return
    setSaving(true)
    setSaved(false)
    setFailure(null)
    try {
      const result = await saveTargets(toSave(values))
      setTarget(result)
      setValues(initialValues(result))
      setSaved(true)
    } catch (error) {
      // What was typed stays. A failed save is never retried by itself.
      setFailure(toFailure(error, values))
    } finally {
      setSaving(false)
    }
  }

  const describedBy = (...ids: (string | false)[]) =>
    ids.filter(Boolean).join(' ') || undefined

  return (
    <>
      {target ? (
        <TargetSummary target={target} />
      ) : (
        <p className="mt-4">No targets yet. Fill in the form and save.</p>
      )}

      <form ref={form} onSubmit={submit} noValidate className="mt-6 space-y-4">
        <h3 className="font-semibold">Your inputs</h3>
        {INPUT_FIELDS.map((field) => {
          const error = failure?.fields[field.name]
          const hintId = `${field.name}-hint`
          const errorId = `${field.name}-error`
          const shared = {
            name: field.name,
            readOnly: saving,
            'aria-invalid': error ? true : undefined,
            'aria-describedby': describedBy(
              !!field.hint && hintId,
              !!error && errorId,
            ),
          }
          const help = (
            <>
              {field.hint && (
                <p id={hintId} className="text-sm text-(--rc-text-muted)">
                  {field.hint}
                </p>
              )}
              {error && <ErrorText id={errorId}>{error}</ErrorText>}
            </>
          )

          if (field.kind === 'radio') {
            return (
              <fieldset key={field.name}>
                <legend>{field.label}</legend>
                <div className="flex gap-6">
                  {field.options.map(([value, label]) => (
                    <label key={value} className="flex min-h-11 gap-2 py-2">
                      <input
                        {...shared}
                        type="radio"
                        value={value}
                        checked={values[field.name] === value}
                        onChange={() => change(field.name, value)}
                      />
                      {label}
                    </label>
                  ))}
                </div>
                {help}
              </fieldset>
            )
          }
          return (
            <div key={field.name}>
              <label htmlFor={field.name}>{field.label}</label>
              {field.kind === 'select' ? (
                <select
                  {...shared}
                  id={field.name}
                  className="field"
                  value={values[field.name]}
                  onChange={(event) => change(field.name, event.target.value)}
                >
                  <option value="">Choose…</option>
                  {field.options.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  {...shared}
                  id={field.name}
                  className="field"
                  inputMode={field.kind}
                  autoComplete="off"
                  value={values[field.name]}
                  onChange={(event) => change(field.name, event.target.value)}
                />
              )}
              {help}
            </div>
          )
        })}

        <h3 className="pt-2 font-semibold">Overrides (optional)</h3>
        <p className="text-sm text-(--rc-text-muted)">
          A value here replaces the calculated one. Leave it empty, or press
          Reset, to use the calculated value. Changes apply when you save.
        </p>
        {DAY_TYPES.map((day) => (
          <fieldset key={day}>
            <legend className="font-semibold">{DAY_LABEL[day]} day</legend>
            {VALUES.map((value) => {
              const name = overrideName(day, value)
              const label = `${DAY_LABEL[day]} day ${VALUE_LABEL[value]}`
              const error = failure?.fields[name]
              const calculated = target?.calculated?.[day][value]
              return (
                <div key={value} className="mt-2">
                  <label htmlFor={name}>{VALUE_LABEL[value]}</label>
                  <div className="flex gap-2">
                    <input
                      id={name}
                      aria-label={`${label} override`}
                      aria-invalid={error ? true : undefined}
                      aria-describedby={describedBy(
                        !!calculated && `${name}-calculated`,
                        !!error && `${name}-error`,
                      )}
                      className="field"
                      inputMode="decimal"
                      autoComplete="off"
                      readOnly={saving}
                      value={values[name]}
                      onChange={(event) => change(name, event.target.value)}
                    />
                    <button
                      type="button"
                      className="button"
                      aria-label={`Reset ${label}`}
                      disabled={saving || !values[name]}
                      onClick={() => change(name, '')}
                    >
                      Reset
                    </button>
                  </div>
                  {calculated && (
                    <p
                      id={`${name}-calculated`}
                      className="text-sm text-(--rc-text-muted)"
                    >
                      Last calculated: {trimDecimal(calculated)}
                    </p>
                  )}
                  {error && <ErrorText id={`${name}-error`}>{error}</ErrorText>}
                </div>
              )
            })}
          </fieldset>
        ))}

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
          {saving ? 'Saving…' : 'Save targets'}
        </button>
        <p role="status" className="min-h-6 text-(--rc-success)">
          {saved && '✓ Saved. These targets apply from today.'}
        </p>
      </form>
    </>
  )
}
