// The form's values are the text the owner typed. The backend checks them, so the
// rules are written once.
import {
  DAY_TYPES,
  VALUES,
  trimDecimal,
  type DayType,
  type FieldProblem,
  type Target,
  type Value,
} from '../api'

type Field = {
  name: string
  label: string
  hint?: string
} & (
  | { kind: 'decimal' | 'numeric' }
  | { kind: 'radio' | 'select'; options: [value: string, label: string][] }
)

/** A heading shown above the field that starts each group. */
export const GROUPS: Record<string, string> = {
  weight_kg: 'About you',
  daily_activity: 'Activity and training',
  fat_loss_rate_pct: 'Your goal',
}

/** In the order shown, which also decides which error gets focus first. */
export const INPUT_FIELDS: Field[] = [
  { name: 'weight_kg', label: 'Weight (kg)', kind: 'decimal' },
  { name: 'height_cm', label: 'Height (cm)', kind: 'decimal' },
  { name: 'age_years', label: 'Age (years)', kind: 'numeric' },
  {
    name: 'sex',
    label: 'Sex (used by the formula)',
    kind: 'radio',
    options: [
      ['female', 'Female'],
      ['male', 'Male'],
    ],
  },
  {
    name: 'body_fat_pct',
    label: 'Body fat % (optional)',
    kind: 'decimal',
  },
  {
    name: 'daily_activity',
    label: 'Daily activity, not counting training',
    kind: 'select',
    options: [
      ['mostly_sitting', 'Mostly sitting'],
      ['some_walking', 'Some walking'],
      ['mostly_on_feet', 'On your feet most of the day'],
    ],
  },
  {
    name: 'training_days_per_week',
    label: 'Training days per week',
    hint: 'This changes the weekly average only.',
    kind: 'numeric',
  },
  {
    name: 'session_minutes',
    label: 'Minutes per session, including rests',
    hint: 'Enter 0 if you have no training days.',
    kind: 'numeric',
  },
  {
    name: 'intensity',
    label: 'Training intensity',
    kind: 'select',
    options: [
      ['light', 'Light'],
      ['moderate', 'Moderate'],
      ['vigorous', 'Vigorous'],
    ],
  },
  {
    name: 'fat_loss_rate_pct',
    label: 'Fat loss per week, % of body weight',
    kind: 'select',
    options: [
      ['0', '0 (no deficit)'],
      ['0.25', '0.25'],
      ['0.5', '0.5'],
      ['0.75', '0.75'],
    ],
  },
]

export const overrideName = (day: DayType, value: Value) => `${day}.${value}`

export function initialValues(target: Target | null) {
  const values: Record<string, string> = {}
  for (const { name } of INPUT_FIELDS) {
    const saved = target?.inputs[name]
    values[name] = saved == null ? '' : trimDecimal(String(saved))
  }
  // The only input with an approved default (docs/TARGETS.md).
  if (!target) values.fat_loss_rate_pct = '0.25'
  for (const day of DAY_TYPES) {
    for (const value of VALUES) {
      const saved = target?.overrides[day][value]
      values[overrideName(day, value)] = saved == null ? '' : trimDecimal(saved)
    }
  }
  return values
}

/**
 * A save holds every input and every override that should apply. Empty ones are left
 * out: for an input the backend then asks for it, and an override is reset.
 */
export function toSave(values: Record<string, string>) {
  const filled = (name: string) => values[name].trim()
  const inputs = Object.fromEntries(
    INPUT_FIELDS.flatMap(({ name }) =>
      filled(name) ? [[name, filled(name)]] : [],
    ),
  )
  const overrides = (day: DayType) =>
    Object.fromEntries(
      VALUES.flatMap((value) => {
        const text = filled(overrideName(day, value))
        return text ? [[value, text]] : []
      }),
    )
  return {
    inputs,
    overrides: { rest: overrides('rest'), gym: overrides('gym') },
  }
}

/** Splits the backend's errors into ones beside a control and ones about the form. */
export function placeErrors(
  problems: FieldProblem[],
  values: Record<string, string>,
) {
  const fields: Record<string, string> = {}
  const general: string[] = []
  for (const { field, message } of problems) {
    const name = field.replace(/^body\.(inputs|overrides)\./, '')
    const text = message.replace(/^Value error, /, '')
    if (name in values) fields[name] = text
    else general.push(text)
  }
  return { fields, general }
}
