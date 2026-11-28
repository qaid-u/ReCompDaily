import { VALUES, trimDecimal, type Value } from '../api'

const SHORT = { kcal: 'kcal', protein_g: 'P', carbs_g: 'C', fat_g: 'F' }

/** One line of calories and macros. A missing amount shows as a dash. */
export const summary = (amounts: Record<Value, string | null>) =>
  VALUES.map((value) => {
    const amount = amounts[value]
    const shown = amount === null ? '—' : trimDecimal(amount)
    return value === 'kcal'
      ? `${shown} ${SHORT[value]}`
      : `${SHORT[value]} ${shown} g`
  }).join(' · ')
