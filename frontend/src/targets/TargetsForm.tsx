import { IconText, type IconName } from '../icons'
import { Fragment, useEffect, useRef, useState } from 'react'
import {
  ApiError,
  DAY_TYPES,
  VALUES,
  saveTargets,
  trimDecimal,
  type Target,
} from '../api'
import Button, { ImplicitSubmit, type ButtonElement } from '../effects/Button'
import { Checkbox, RadioGroup, Slider } from '../effects/choices'
import { useSakuga } from '../effects/loader'
import { useOnline } from '../online'
import { ErrorText } from '../ui'
import {
  GROUPS,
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

const GROUP_ICON: Record<string, IconName> = {
  weight_kg: 'user',
  daily_activity: 'dumbbell',
  fat_loss_rate_pct: 'target',
}

const hasOverride = (values: Record<string, string>) =>
  DAY_TYPES.some((day) =>
    VALUES.some((value) => values[overrideName(day, value)] !== ''),
  )

export default function TargetsForm({ initial }: { initial: Target | null }) {
  const [target, setTarget] = useState(initial)
  const [values, setValues] = useState(() => initialValues(initial))
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [failure, setFailure] = useState<Failure | null>(null)
  const form = useRef<HTMLFormElement>(null)
  const summary = useRef<HTMLDivElement>(null)
  const submitButton = useRef<ButtonElement>(null)
  const online = useOnline()
  const sakugaRadio = useSakuga('radio')
  const sakugaSlider = useSakuga('slider')
  const [showOverrides, setShowOverrides] = useState(() =>
    hasOverride(initialValues(initial)),
  )

  // `general` is new for each failed save and kept while errors are typed away.
  const general = failure?.general
  useEffect(() => {
    if (!general) return
    const invalid = form.current?.querySelector<HTMLElement>(
      '[aria-invalid="true"]',
    )
    // A message about the whole form comes first, then the first marked field.
    ;(general.length > 0 ? summary.current : invalid)?.focus()
  }, [general])

  function change(name: string, value: string) {
    // The reply replaces the form, so an edit made during a save would be lost.
    // readOnly does not cover radios and selects.
    if (saving) return
    setValues((current) => ({ ...current, [name]: value }))
    setSaved(false)
    setFailure((current) => {
      if (!current) return current
      const fields = { ...current.fields }
      delete fields[name]
      return { ...current, fields }
    })
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (saving || !online) return
    setSaving(true)
    setSaved(false)
    setFailure(null)
    try {
      const result = await saveTargets(toSave(values))
      setTarget(result)
      setValues(initialValues(result))
      setSaved(true)
      submitButton.current?.done?.() // only after a confirmed save
    } catch (error) {
      // What was typed stays. A failed save is never retried by itself.
      const found = toFailure(error, values)
      // A marked override must be on screen to take the focus.
      if (Object.keys(found.fields).some((name) => name.includes('.'))) {
        setShowOverrides(true)
      }
      setFailure(found)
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
        <ImplicitSubmit disabled={saving || !online} />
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

          const heading = GROUPS[field.name] && (
            <h3 className="pt-4 text-lg">
              <IconText icon={GROUP_ICON[field.name] ?? 'info'}>
                {GROUPS[field.name]}
              </IconText>
            </h3>
          )
          const slider = sakugaSlider && field.name === 'fat_loss_rate_pct'
          // With animations on, every choice is shown at once as a radio group.
          const radios =
            field.kind === 'radio' || (field.kind === 'select' && sakugaRadio)

          if (slider || (radios && 'options' in field)) {
            return (
              <Fragment key={field.name}>
                {heading}
                <fieldset
                  tabIndex={-1}
                  aria-invalid={shared['aria-invalid']}
                  aria-describedby={shared['aria-describedby']}
                >
                  <legend className="font-semibold">{field.label}</legend>
                  {slider ? (
                    <Slider
                      id={field.name}
                      label={field.label}
                      min={0}
                      max={0.75}
                      step={0.25}
                      unit="%"
                      value={values[field.name]}
                      disabled={saving}
                      onChange={(value) => change(field.name, value)}
                    />
                  ) : (
                    'options' in field && (
                      <RadioGroup
                        label={field.label}
                        name={field.name}
                        options={field.options}
                        value={values[field.name]}
                        disabled={saving}
                        onChange={(value) => change(field.name, value)}
                      />
                    )
                  )}
                  {help}
                </fieldset>
              </Fragment>
            )
          }
          return (
            <Fragment key={field.name}>
              {heading}
              <div>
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
                    inputMode={
                      field.kind === 'decimal' || field.kind === 'numeric'
                        ? field.kind
                        : undefined
                    }
                    autoComplete="off"
                    value={values[field.name]}
                    onChange={(event) => change(field.name, event.target.value)}
                  />
                )}
                {help}
              </div>
            </Fragment>
          )
        })}

        <div className="pt-4">
          <Checkbox checked={showOverrides} onChange={setShowOverrides}>
            Set my own targets
          </Checkbox>
        </div>
        {!showOverrides && hasOverride(values) && (
          <p className="text-sm">
            Your own targets are hidden but still apply.
          </p>
        )}
        <div hidden={!showOverrides} className="space-y-4">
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
                    {error && (
                      <ErrorText id={`${name}-error`}>{error}</ErrorText>
                    )}
                  </div>
                )
              })}
            </fieldset>
          ))}
        </div>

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
        <div className="save-bar">
          <Button
            ref={submitButton}
            variant="primary"
            type="submit"
            disabled={saving || !online}
          >
            <IconText icon="check">
              {saving ? 'Saving…' : 'Save targets'}
            </IconText>
          </Button>
        </div>
        <p role="status" className="min-h-6 text-(--rc-success)">
          {saved && '✓ Saved. These targets apply from today.'}
        </p>
      </form>
    </>
  )
}
