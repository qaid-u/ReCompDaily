// Choosing controls: radio group, tabs, checkbox, slider and the day switch. Each
// has a native twin for when animations are off.
import { useRef } from 'react'
import { useElementEvent, useElementValue } from './elements'
import { useSakuga } from './loader'

export type Options = [value: string, label: string][]

type Valued = HTMLElement & { value: string }
type Checkable = HTMLElement & { checked: boolean }

export function RadioGroup({
  label,
  name,
  options,
  value,
  disabled,
  onChange,
}: {
  label: string
  name: string
  options: Options
  value: string
  disabled?: boolean
  onChange: (value: string) => void
}) {
  const sakuga = useSakuga('radio')
  const ref = useRef<Valued>(null)
  useElementEvent(ref, 'change', (el) => onChange(el.value), sakuga)
  useElementValue(ref, 'value', value)

  if (sakuga) {
    return (
      <sakuga-radio
        ref={ref}
        class="mt-1 block"
        label={label}
        disabled={disabled}
      >
        {options.map(([option, text]) => (
          <option key={option} value={option}>
            {text}
          </option>
        ))}
      </sakuga-radio>
    )
  }
  return (
    <div role="radiogroup" aria-label={label}>
      {options.map(([option, text]) => (
        <label key={option} className="flex min-h-11 items-center gap-2">
          <input
            type="radio"
            name={name}
            value={option}
            checked={value === option}
            // Not disabled while saving, which would drop keyboard focus.
            onChange={() => {
              if (!disabled) onChange(option)
            }}
          />
          {text}
        </label>
      ))}
    </div>
  )
}

/** Only draws the tabs. The caller shows the matching panel. */
export function Tabs({
  label,
  options,
  selected,
  onChange,
}: {
  label: string
  options: Options
  selected: number
  onChange: (index: number) => void
}) {
  const sakuga = useSakuga('tabs')
  const ref = useRef<HTMLElement & { selected: number }>(null)
  useElementEvent(
    ref,
    'change',
    (_, event) =>
      onChange((event as CustomEvent<{ index: number }>).detail.index),
    sakuga,
  )
  useElementValue(ref, 'selected', selected)

  if (sakuga) {
    return (
      <sakuga-tabs ref={ref} class="mt-3 block" label={label}>
        {options.map(([option, text]) => (
          <option key={option} value={option}>
            {text}
          </option>
        ))}
      </sakuga-tabs>
    )
  }
  return (
    <div
      role="tablist"
      aria-label={label}
      className="mt-3 flex gap-1 rounded-full border-2 border-(--rc-border) p-1"
      onKeyDown={(event) => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key]
        if (!step) return
        event.preventDefault()
        const next = (selected + step + options.length) % options.length
        onChange(next)
        event.currentTarget.querySelectorAll('button')[next]?.focus()
      }}
    >
      {options.map(([option, text], index) => (
        <button
          key={option}
          type="button"
          role="tab"
          aria-selected={index === selected}
          tabIndex={index === selected ? 0 : -1}
          className="min-h-11 flex-1 cursor-pointer rounded-full font-bold aria-selected:bg-(--rc-accent) aria-selected:font-extrabold"
          onClick={() => onChange(index)}
        >
          {text}
        </button>
      ))}
    </div>
  )
}

export function Checkbox({
  checked,
  onChange,
  children,
}: {
  checked: boolean
  onChange: (checked: boolean) => void
  children: string
}) {
  const sakuga = useSakuga('checkbox')
  const ref = useRef<Checkable>(null)
  useElementEvent(ref, 'change', (el) => onChange(el.checked), sakuga)
  useElementValue(ref, 'checked', checked)

  if (sakuga) {
    return (
      <sakuga-checkbox ref={ref} class="block py-1">
        {children}
      </sakuga-checkbox>
    )
  }
  return (
    <label className="flex min-h-11 items-center gap-2 font-bold">
      <input
        type="checkbox"
        className="size-5"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
      {children}
    </label>
  )
}

export function Slider({
  id,
  label,
  min,
  max,
  step,
  unit,
  value,
  disabled,
  onChange,
}: {
  id: string
  label: string
  min: number
  max: number
  step: number
  unit: string
  value: string
  disabled?: boolean
  onChange: (value: string) => void
}) {
  const sakuga = useSakuga('slider')
  const ref = useRef<Valued>(null)
  useElementEvent(ref, 'input', (el) => onChange(el.value), sakuga)
  useElementValue(ref, 'value', value)

  if (sakuga) {
    return (
      <sakuga-slider
        ref={ref}
        id={id}
        class="sk-wide block"
        label={label}
        min={min}
        max={max}
        step={step}
        unit={unit}
        value={value}
        disabled={disabled}
      />
    )
  }
  return (
    <div className="flex items-center gap-3">
      <input
        id={id}
        type="range"
        aria-label={label}
        className="min-h-11 flex-1 accent-(--rc-primary)"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(event) => {
          if (!disabled) onChange(event.target.value)
        }}
      />
      <output htmlFor={id} className="w-16 text-right font-extrabold">
        {value}
        {unit}
      </output>
    </div>
  )
}

/**
 * The Sakuga switch for the day type. It flips as soon as it is pressed, so it is
 * set back if the save fails: `value` is what is saved, or being saved.
 */
export function DaySwitch({
  gym,
  busy,
  onChange,
}: {
  gym: boolean
  busy: boolean
  onChange: (gym: boolean) => void
}) {
  const ref = useRef<Checkable>(null)
  useElementEvent(ref, 'change', (el) => {
    if (busy) el.checked = gym
    else onChange(el.checked)
  })
  useElementValue(ref, 'checked', gym)
  return <sakuga-toggle ref={ref} label="Gym day" />
}

export function Switch({
  label,
  checked,
  onChange,
}: {
  label: string
  checked: boolean
  onChange: (checked: boolean) => void
}) {
  const sakuga = useSakuga('toggle')
  if (sakuga) {
    return <SakugaSwitch label={label} checked={checked} onChange={onChange} />
  }
  return (
    <label className="flex min-h-11 items-center gap-2 font-bold">
      <input
        type="checkbox"
        role="switch"
        className="size-5"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
      {label}
    </label>
  )
}

function SakugaSwitch({
  label,
  checked,
  onChange,
}: {
  label: string
  checked: boolean
  onChange: (checked: boolean) => void
}) {
  const ref = useRef<Checkable>(null)
  useElementEvent(ref, 'change', (el) => onChange(el.checked))
  useElementValue(ref, 'checked', checked)
  return (
    <div className="flex items-end justify-between gap-2">
      <span className="pb-8 font-bold">{label}</span>
      <sakuga-toggle ref={ref} label={label} />
    </div>
  )
}
