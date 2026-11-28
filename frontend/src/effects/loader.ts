// Loads the Sakuga controls (public/sakuga, MIT) and remembers whether this device
// wants them. A control that is off or failed to load is replaced by a native one.
import { useSyncExternalStore } from 'react'

export const CONTROLS = [
  'button',
  'toggle',
  'slider',
  'checkbox',
  'radio',
  'input',
  'tabs',
  'progress',
  'rating',
  'toast',
  'tooltip',
] as const
export type Control = (typeof CONTROLS)[number]

const KEY = 'recomp-animations'
const TIMEOUT_MS = 4000
const listeners = new Set<() => void>()

function changed() {
  listeners.forEach((listener) => listener())
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** On unless the owner turned it off. Storage can be blocked; that is not fatal. */
export function animationsWanted() {
  try {
    return localStorage.getItem(KEY) !== 'off'
  } catch {
    return true
  }
}

export const reducedMotion = () =>
  window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false

const loading = new Map<Control, Promise<void>>()

/** A plain script tag, not a module. It resolves even if the file fails. */
export function loadControl(name: Control) {
  let started = loading.get(name)
  if (!started) {
    started = new Promise<void>((resolve) => {
      const script = document.createElement('script')
      script.src = `/sakuga/${name}.js`
      const timer = setTimeout(resolve, TIMEOUT_MS)
      const finish = () => {
        clearTimeout(timer)
        changed()
        resolve()
      }
      script.onload = finish
      script.onerror = () => {
        loading.delete(name) // so that turning animations on again retries
        script.remove()
        finish()
      }
      document.head.append(script)
    })
    loading.set(name, started)
  }
  return started
}

/** Loads every control, reporting how many are done. */
export async function loadControls(
  onStep: (done: number, total: number) => void = () => {},
) {
  let done = 0
  await Promise.all(
    CONTROLS.map((name) =>
      loadControl(name).then(() => onStep(++done, CONTROLS.length)),
    ),
  )
}

export function setAnimations(on: boolean) {
  try {
    localStorage.setItem(KEY, on ? 'on' : 'off')
  } catch {
    // Not remembered; it still applies until the page is closed.
  }
  override = on
  changed()
  if (on) void loadControls()
}

let override: boolean | null = null

export const animationsOn = () => override ?? animationsWanted()

export const useAnimationsSetting = () =>
  useSyncExternalStore(subscribe, animationsOn)

/** True when the Sakuga element for `name` should be drawn. */
export const useSakuga = (name: Control) =>
  useSyncExternalStore(
    subscribe,
    () => animationsOn() && !!customElements.get(`sakuga-${name}`),
  )
