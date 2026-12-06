// One bodyweight reading per date, and its 7-day average (FR-018).
import { IconText } from '../icons'
import { useEffect, useRef, useState } from 'react'
import {
  ApiError,
  getWeights,
  saveWeight,
  trimDecimal,
  type Weights,
} from '../api'
import Button, { ImplicitSubmit, type ButtonElement } from '../effects/Button'
import { Help } from '../effects/feedback'
import { useOnline } from '../online'
import { formatDate } from '../targets/dates'
import { ErrorText, LoadError, Loading, PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import TrendChart from './TrendChart'

export default function WeightScreen() {
  const { state, reload } = useLoad(getWeights)
  return (
    <>
      <PageTitle icon="weight">Weight</PageTitle>
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' && <WeightLog initial={state.data} />}
    </>
  )
}

type Failure = { weight?: string; date?: string; general?: string }

function toFailure(error: unknown): Failure {
  if (error instanceof ApiError) {
    if (error.code === 'future_date') {
      return { date: 'This date is in the future.' }
    }
    const weight = error.errors.find((e) => e.field === 'body.weight_kg')
    if (weight) return { weight: weight.message.replace(/^Value error, /, '') }
  }
  return {
    general: 'Check that the app is running, then try again.',
  }
}

function WeightLog({ initial }: { initial: Weights }) {
  const [log, setLog] = useState(initial)
  const [date, setDate] = useState(initial.today)
  const [weight, setWeight] = useState('')
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [failure, setFailure] = useState<Failure | null>(null)
  const button = useRef<ButtonElement>(null)
  const weightField = useRef<HTMLInputElement>(null)
  const dateField = useRef<HTMLInputElement>(null)
  const online = useOnline()

  useEffect(() => {
    if (failure?.weight) weightField.current?.focus()
    else if (failure?.date) dateField.current?.focus()
  }, [failure])

  const existing = log.readings.find((reading) => reading.date === date)
  const latest = log.readings[log.readings.length - 1]

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (saving || !online) return
    setSaving(true)
    setSaved(false)
    setFailure(null)
    try {
      setLog(await saveWeight(date, weight.trim()))
      setWeight('')
      setSaved(true)
      button.current?.done?.() // only after a confirmed save
    } catch (error) {
      // What was typed stays. A failed save is never retried by itself.
      setFailure(toFailure(error))
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <form onSubmit={submit} noValidate className="hero-card mt-4 space-y-3">
        <ImplicitSubmit disabled={saving || !online} />
        <div>
          <label htmlFor="weight" className="font-extrabold">
            Weight (kg)
          </label>
          <input
            ref={weightField}
            id="weight"
            className="field"
            inputMode="decimal"
            autoComplete="off"
            readOnly={saving}
            value={weight}
            aria-invalid={failure?.weight ? true : undefined}
            aria-describedby={failure?.weight ? 'weight-error' : undefined}
            onChange={(event) => {
              if (saving) return
              setWeight(event.target.value)
              setSaved(false)
              setFailure((current) => (current?.weight ? null : current))
            }}
          />
          {failure?.weight && (
            <ErrorText id="weight-error">{failure.weight}</ErrorText>
          )}
        </div>
        <div>
          <label htmlFor="weight-date" className="font-extrabold">
            Date
          </label>
          <input
            ref={dateField}
            id="weight-date"
            type="date"
            className="field"
            max={log.today}
            readOnly={saving}
            value={date}
            aria-invalid={failure?.date ? true : undefined}
            aria-describedby={failure?.date ? 'date-error' : undefined}
            onChange={(event) => {
              if (saving) return
              setDate(event.target.value)
              setSaved(false)
              setFailure((current) => (current?.date ? null : current))
            }}
          />
          {failure?.date && (
            <ErrorText id="date-error">{failure.date}</ErrorText>
          )}
        </div>
        {existing && (
          <p className="text-sm">
            This replaces the {trimDecimal(existing.weight_kg)} kg saved for
            this date.
          </p>
        )}
        {failure && (
          <div role="alert">
            <ErrorText>Not saved. Your input is kept.</ErrorText>
            {failure.general && <p>{failure.general}</p>}
          </div>
        )}
        <Button
          ref={button}
          variant="primary"
          type="submit"
          disabled={saving || !online || !date}
        >
          <IconText icon="check">{saving ? 'Saving…' : 'Save weight'}</IconText>
        </Button>
        <p role="status" className="min-h-6 text-(--rc-success)">
          {saved && '✓ Weight saved'}
        </p>
      </form>

      <h2 className="mt-6 text-xl">
        <IconText icon="progress">7-day trend</IconText>
      </h2>
      {!latest ? (
        <p className="mt-2">No readings yet.</p>
      ) : (
        <>
          <p className="mt-2">
            <strong className="text-[32px] tabular-nums">
              {trimDecimal(latest.trend_kg)} kg
            </strong>{' '}
            average to {formatDate(latest.date)}
          </p>
          <div className="flex justify-center">
            <Help
              label="How is the trend worked out?"
              text="Each average covers the readings in the 7 days ending on that date."
            />
          </div>
          <TrendChart readings={log.readings} />
          <p className="text-sm text-(--rc-text-muted)">
            Dots are readings. The line is the 7-day average. Missing days are
            skipped.
          </p>
          <table className="mt-3 w-full text-left tabular-nums">
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col" className="text-right">
                  kg
                </th>
                <th scope="col" className="text-right">
                  Average
                </th>
                <th scope="col">
                  <span className="sr-only">Correct</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {log.readings.toReversed().map((reading) => (
                <tr
                  key={reading.date}
                  className="border-t border-(--rc-accent)"
                >
                  <th scope="row" className="py-1 text-sm font-semibold">
                    {formatDate(reading.date)}
                  </th>
                  <td className="text-right">
                    {trimDecimal(reading.weight_kg)}
                  </td>
                  <td className="text-right">
                    {trimDecimal(reading.trend_kg)}
                  </td>
                  <td className="text-right">
                    <button
                      type="button"
                      className="min-h-11 min-w-11 cursor-pointer text-sm underline"
                      aria-label={`Correct the reading for ${formatDate(reading.date)}`}
                      disabled={saving}
                      onClick={() => {
                        setDate(reading.date)
                        setWeight(trimDecimal(reading.weight_kg))
                        setSaved(false)
                        setFailure(null)
                        weightField.current?.focus()
                      }}
                    >
                      Edit
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </>
  )
}
