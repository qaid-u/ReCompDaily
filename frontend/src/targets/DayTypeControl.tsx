// The gym or rest choice for one day, used by Today and History.
import Icon from '../icons'
import { useState } from 'react'
import { DAY_TYPES, saveDayType, type Day, type DayType } from '../api'
import { DaySwitch } from '../effects/choices'
import { useSakuga } from '../effects/loader'
import { useOnline } from '../online'
import { ErrorText } from '../ui'
import { DAY_LABEL } from './labels'

export default function DayTypeControl({
  day,
  onSaved,
}: {
  day: Day
  onSaved: (day: Day) => void
}) {
  // The choice being saved. The day itself changes only once the server has it.
  const [pending, setPending] = useState<DayType | null>(null)
  const [message, setMessage] = useState<'saved' | 'failed' | null>(null)
  const online = useOnline()
  const sakuga = useSakuga('toggle')

  async function choose(dayType: DayType) {
    if (pending || !online) return
    setPending(dayType)
    setMessage(null)
    try {
      onSaved(await saveDayType(day.date, dayType))
      setMessage('saved')
    } catch {
      setMessage('failed')
    } finally {
      setPending(null)
    }
  }

  return (
    <>
      {sakuga ? (
        <section
          aria-label="Day type"
          aria-busy={!!pending}
          className="card mt-3 flex items-center justify-between gap-2 py-2"
        >
          <div>
            <h2 className="flex items-center gap-2 text-lg">
              <Icon name={day.day_type === 'gym' ? 'dumbbell' : 'moon'} />
              {DAY_LABEL[day.day_type]} day
            </h2>
            <p className="text-sm text-(--rc-text-muted)">
              Switch on for a gym day
            </p>
          </div>
          <DaySwitch
            gym={(pending ?? day.day_type) === 'gym'}
            busy={!!pending || !online}
            onChange={(gym) => void choose(gym ? 'gym' : 'rest')}
          />
        </section>
      ) : (
        <fieldset className="mt-4" aria-busy={!!pending}>
          <legend className="font-extrabold">Day type</legend>
          <div className="mt-2 flex gap-1 rounded-full border-2 border-(--rc-border) p-1">
            {DAY_TYPES.map((dayType) => (
              <label
                key={dayType}
                className="flex min-h-11 flex-1 cursor-pointer items-center justify-center gap-2 rounded-full font-bold has-checked:bg-(--rc-accent) has-checked:font-extrabold"
              >
                <input
                  type="radio"
                  name="day-type"
                  className="accent-(--rc-primary)"
                  checked={day.day_type === dayType}
                  // Not disabled while saving, which would drop keyboard focus.
                  onChange={() => void choose(dayType)}
                />
                <Icon
                  name={dayType === 'gym' ? 'dumbbell' : 'moon'}
                  size={18}
                />
                {DAY_LABEL[dayType]}
              </label>
            ))}
          </div>
        </fieldset>
      )}
      <div role="status" className="min-h-6 text-sm">
        {pending && 'Saving…'}
        {message === 'saved' && '✓ Saved'}
        {message === 'failed' && (
          <ErrorText>
            Not saved. Still showing a {DAY_LABEL[day.day_type].toLowerCase()}{' '}
            day. Try again.
          </ErrorText>
        )}
      </div>
    </>
  )
}
