// Arithmetic on what is being typed, in whole hundredths so that no floating
// point is used (docs/DATA-MODEL.md). Totals of saved meals come from the backend.
import {
  VALUES,
  trimDecimal,
  type Item,
  type ItemField,
  type Totals,
  type Value,
} from '../api'

const LARGEST = 99_999_999n // 999999.99, the most that can be stored

/** "70.5" is 7050n. Blank, negative, too precise or too large text is null. */
export function hundredths(text: string): bigint | null {
  const match = /^(\d*)(?:\.(\d{0,2}))?$/.exec(text.trim())
  if (!match || !(match[1] || match[2])) return null
  const [, whole, part = ''] = match
  const amount = BigInt(whole || '0') * 100n + BigInt(part.padEnd(2, '0'))
  return amount <= LARGEST ? amount : null
}

const decimal = (amount: bigint) =>
  trimDecimal(`${amount / 100n}.${String(amount % 100n).padStart(2, '0')}`)

/** A value that any item leaves blank or invalid has no total. */
export function draftTotals(items: Item[]) {
  const total = (value: Value) => {
    let sum = 0n
    for (const item of items) {
      const amount = hundredths(item[value])
      if (amount === null) return null
      sum += amount
    }
    return decimal(sum)
  }
  return Object.fromEntries(
    VALUES.map((value) => [value, total(value)]),
  ) as Record<Value, string | null>
}

/**
 * The calories and macros of `loaded` for another quantity, rounded half up.
 * They stay as loaded while the quantity cannot be used or the unit differs.
 */
export function valuesFor(loaded: Item, quantity: string, unit: string) {
  const from = hundredths(loaded.quantity)
  const to = hundredths(quantity)
  const usable = unit.trim() === loaded.unit
  return Object.fromEntries(
    VALUES.map((value) => {
      const amount = hundredths(loaded[value])
      if (!usable || !from || !to || amount === null) {
        return [value, loaded[value]]
      }
      return [value, decimal((2n * amount * to + from) / (2n * from))]
    }),
  ) as Totals
}

/** An item being typed. `loaded` is the saved item that its values scale from. */
export type DraftItem = Item & {
  id: string
  loaded?: Item
  /** An AI estimate whose calories do not match its macros, until a value is typed. */
  flagged?: boolean
}

/** The item after the owner types in one field. */
export function typed(
  item: DraftItem,
  field: ItemField,
  text: string,
): DraftItem {
  const next = { ...item, [field]: text }
  if (VALUES.some((value) => value === field)) delete next.flagged
  if (!item.loaded || field === 'name') return next
  if (field === 'quantity' || field === 'unit') {
    return { ...next, ...valuesFor(item.loaded, next.quantity, next.unit) }
  }
  // Calories or macros typed by the owner are not scaled over, then or later.
  return { ...next, loaded: undefined }
}
