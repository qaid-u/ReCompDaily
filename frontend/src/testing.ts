// A fake of the backend for the screen tests.
import { cleanup } from '@testing-library/react'
import { vi } from 'vitest'

type Reply = { status?: number; body: unknown }
let replies: Record<string, Reply[]> = {}
export let calls: { key: string; body: unknown }[] = []

/** Each request takes the next reply listed for it. The last one repeats. */
export function reply(key: string, ...listed: Reply[]) {
  replies[key] = listed
}

/** Makes a request fail as if the app could not be reached. */
export function unreachable(key: string) {
  delete replies[key]
}

export const problem = (
  code: string,
  ...fields: [string, string][]
): Reply => ({
  status: { meal_id_reused: 409, meal_not_found: 404 }[code] ?? 422,
  body: {
    code,
    errors: fields.map(([field, message]) => ({ field, message })),
  },
})

/** The body of the first request with this key. */
export const sent = (key: string) =>
  calls.find((call) => call.key === key)?.body

export const noMeals = {
  date: '2026-01-15',
  meals: [],
  totals: { kcal: '0.00', protein_g: '0.00', carbs_g: '0.00', fat_g: '0.00' },
}

export function startFakeApi() {
  replies = {}
  calls = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init: RequestInit) => {
      const key = `${init.method ?? 'GET'} ${url.replace('/api/v1', '')}`
      calls.push({
        key,
        body: typeof init.body === 'string' ? JSON.parse(init.body) : init.body,
      })
      const listed = replies[key]
      if (!listed) throw new TypeError('network error')
      const { status = 200, body } =
        listed.length > 1 ? listed.shift()! : listed[0]
      const content = status === 204 ? null : JSON.stringify(body)
      return new Response(content, { status })
    }),
  )
  window.location.hash = ''
}

export function stopFakeApi() {
  cleanup()
  vi.unstubAllGlobals()
}
