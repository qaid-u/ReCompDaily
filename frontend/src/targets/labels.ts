import type { DayType, Value } from '../api'

export const DAY_LABEL: Record<DayType, string> = { rest: 'Rest', gym: 'Gym' }

export const VALUE_LABEL: Record<Value, string> = {
  kcal: 'Calories (kcal)',
  protein_g: 'Protein (g)',
  carbs_g: 'Carbs (g)',
  fat_g: 'Fat (g)',
}
