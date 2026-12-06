// The backend's routes. Decimals travel as strings: never turn them into
// numbers. The backend does every calculation on saved data; only an unsaved
// draft is worked out in the browser (entries/draftMath.ts).

export const DAY_TYPES = ['rest', 'gym'] as const
export type DayType = (typeof DAY_TYPES)[number]
export const VALUES = ['kcal', 'protein_g', 'carbs_g', 'fat_g'] as const
export type Value = (typeof VALUES)[number]

export type Amounts = Record<Value, string | null>
export type ByDayType = Record<DayType, Amounts>

export type Target = {
  effective_from: string
  inputs: Record<string, string | number | null>
  calculated: ByDayType | null
  overrides: ByDayType
  effective: ByDayType
  weekly_average_kcal: string
  floor_applied: boolean
}
export type CurrentTargets = { today: string; target: Target | null }
export type Day = { date: string; day_type: DayType; target: Amounts | null }
export type FieldProblem = { field: string; message: string }

export class ApiError extends Error {
  code: string
  errors: FieldProblem[]

  constructor(code: string, errors: FieldProblem[] = []) {
    super(code)
    this.code = code
    this.errors = errors
  }
}

// How many requests are running, for the loading bar at the top of the screen.
let running = 0
const watchers = new Set<() => void>()
export const isBusy = () => running > 0
export function watchBusy(watcher: () => void) {
  watchers.add(watcher)
  return () => {
    watchers.delete(watcher)
  }
}
async function tracked<T>(task: () => Promise<T>) {
  running += 1
  watchers.forEach((watcher) => watcher())
  try {
    return await task()
  } finally {
    running -= 1
    watchers.forEach((watcher) => watcher())
  }
}

const request = <T>(
  path: string,
  body?: unknown,
  method = body === undefined ? 'GET' : 'PUT',
  timeout = 20_000,
) => tracked(() => send<T>(path, body, method, timeout))

async function send<T>(
  path: string,
  body: unknown,
  method: string,
  timeout: number,
): Promise<T> {
  let response: Response
  let data: unknown
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      cache: 'no-store',
      signal: AbortSignal.timeout(timeout),
      ...(body instanceof Blob
        ? { headers: { 'Content-Type': body.type }, body }
        : body !== undefined && {
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
          }),
    })
    // A removal is answered with no content.
    data = response.status === 204 ? undefined : await response.json()
  } catch {
    throw new ApiError('unreachable')
  }
  if (!response.ok) {
    const problem = data as { code?: string; errors?: FieldProblem[] }
    throw new ApiError(problem.code ?? 'unknown', problem.errors)
  }
  return data as T
}

export const getTargets = () => request<CurrentTargets>('/targets')

export const saveTargets = (save: {
  inputs: Record<string, string>
  overrides: Record<DayType, Partial<Record<Value, string>>>
}) => request<Target>('/targets', save)

export const getDay = (date: string) => request<Day>(`/days/${date}`)

export const saveDayType = (date: string, dayType: DayType) =>
  request<Day>(`/days/${date}/day-type`, { day_type: dayType })

export const ITEM_TEXT = ['name', 'quantity', 'unit'] as const
export type ItemField = (typeof ITEM_TEXT)[number] | Value

export type Item = Record<ItemField, string>
export type SavedItem = Item & { id: string }
export type Totals = Record<Value, string>
export type Meal = {
  id: string
  logged_at: string
  local_date: string
  items: SavedItem[]
  totals: Totals
  /** The owner's stars, 1 to 5. null is not rated. */
  rating: number | null
}
export type DayMeals = { date: string; meals: Meal[]; totals: Totals }

export type Comparison = {
  day_type: DayType
  values: Record<
    Value,
    {
      eaten: string
      target: string
      difference: string
      status: 'left' | 'over' | 'on_target'
      percent: number
    }
  >
}
/** Worked out by the backend from the records. Nothing of it is stored. */
export type Progress = {
  today: string
  streak: { current: number; best: number; logged_today: boolean }
  xp: number
  level: number
  level_xp: number
  level_size: number
  days_logged: number
  badges: { id: string; earned: boolean; progress: number; goal: number }[]
  comparison: Comparison | null
}

export const getProgress = () => request<Progress>('/progress')

export const getDayMeals = (date: string) =>
  request<DayMeals>(`/days/${date}/meals`)

/** `logged` is the days with a meal that is not removed. */
export type Month = { month: string; logged: string[]; gym: string[] }

export const getMonth = (month: string) => request<Month>(`/calendar/${month}`)

/** Sending the same ID and items again stores nothing new. */
/** `day`: a past date to add to; without it the server's time is used. */
export const createMeal = (meal: {
  id: string
  items: Partial<Item>[]
  day?: string
}) => request<Meal>('/meals', meal, 'POST')

export type EstimatedItem = Item & { flagged: boolean }

/** A draft from meal text. Saves nothing. The server allows the provider 30 seconds. */
export const estimateMeal = (text: string) =>
  request<{ items: EstimatedItem[] }>('/estimates', { text }, 'POST', 35_000)

/** A draft from a JPEG (see shrinkPhoto). Nothing is stored; the server keeps no photo. */
export const estimatePhoto = (photo: Blob) =>
  request<{ items: EstimatedItem[] }>('/estimates/photo', photo, 'POST', 35_000)

export type AiUsage = {
  today: number
  limit: number
  tokens_in_today: number
  tokens_out_today: number
  tokens_in_total: number
  tokens_out_total: number
}
export const getAiUsage = () => request<AiUsage>('/ai-usage')

export const getMeal = (id: string) => request<Meal>(`/meals/${id}`)

/** Replaces the entry's items with these, in this order. */
export const editMeal = (
  id: string,
  items: (Partial<Item> & { id: string })[],
) => request<Meal>(`/meals/${id}`, { items })

/** Hides the entry; the backend keeps it. Removing it again is harmless. */
export const removeMeal = (id: string) =>
  request<void>(`/meals/${id}`, undefined, 'DELETE')

/** null removes the rating. */
export const rateMeal = (id: string, rating: number | null) =>
  request<Meal>(`/meals/${id}/rating`, { rating })

export type Weight = { date: string; weight_kg: string; trend_kg: string }
export type Weights = { today: string; readings: Weight[] }

export const getWeights = () => request<Weights>('/weights')

/** One reading per date: saving a date again replaces it. */
export const saveWeight = (date: string, weight: string) =>
  request<Weights>(`/weights/${date}`, { weight_kg: weight })

/** A meal kept for reuse. `name_key` is the name as the match rule reads it. */
export type SavedFood = {
  id: string
  name: string
  name_key: string
  items: SavedItem[]
  totals: Totals
}

export const getSavedFoods = () => request<SavedFood[]>('/saved-foods')

/** Saves a copy of the items under a name. It does not log a meal. */
export const saveSavedFood = (food: { name: string; items: Partial<Item>[] }) =>
  request<SavedFood>('/saved-foods', food, 'POST')

/** The same rule as the backend's: lower case, trimmed, spaces made one. */
export const nameKey = (name: string) =>
  name.trim().replace(/\s+/g, ' ').toLowerCase()

export type ExportCounts = {
  meals: number
  meal_items: number
  target_sets: number
  day_settings: number
  weights: number
  saved_foods: number
  saved_food_items: number
}
export type ExportFile = { name: string; text: string; counts: ExportCounts }

/** Throws unless `text` is a whole export holding as many records as it says. */
function readExport(text: string): ExportFile {
  const file = JSON.parse(text) as {
    format: string
    version: number
    exported_at: string
    counts: ExportCounts
    meals: { items: unknown[] }[]
    target_sets: unknown[]
    day_settings: unknown[]
    weights: unknown[]
    saved_foods: { items: unknown[] }[]
  }
  const found: ExportCounts = {
    meals: file.meals.length,
    meal_items: file.meals.reduce((sum, meal) => sum + meal.items.length, 0),
    target_sets: file.target_sets.length,
    day_settings: file.day_settings.length,
    weights: file.weights.length,
    saved_foods: file.saved_foods.length,
    saved_food_items: file.saved_foods.reduce(
      (sum, food) => sum + food.items.length,
      0,
    ),
  }
  const names = Object.keys(found) as (keyof ExportCounts)[]
  if (
    file.format !== 'recomp-export' ||
    file.version !== 3 ||
    names.some((name) => found[name] !== file.counts[name])
  ) {
    throw new ApiError('incomplete_export')
  }
  const day = file.exported_at.slice(0, 10)
  return { name: `recomp-export-${day}.json`, text, counts: found }
}

/**
 * The file is kept as the text that arrived, so nothing in it is rewritten.
 * `onStep` reports the real stages of the work, from 0 to 1.
 */
export const getExport = (onStep: (done: number) => void = () => {}) =>
  tracked(async () => {
    onStep(0.15)
    const response = await fetch('/api/v1/export', {
      cache: 'no-store',
      signal: AbortSignal.timeout(60_000),
    })
    if (!response.ok) throw new ApiError('unknown')
    onStep(0.6) // the backend has built the file
    const text = await response.text()
    onStep(0.9) // all of it has arrived; its counts are checked next
    const file = readExport(text)
    onStep(1)
    return file
  })

/** "1910.00" becomes "1910" and "70.50" becomes "70.5", without using numbers. */
export const trimDecimal = (value: string) =>
  value.includes('.') ? value.replace(/\.?0+$/, '') : value
