// Types and the two hooks that connect a Sakuga element to React. State is set as
// properties through a ref, and events are heard with addEventListener.
import { useEffect, useRef, type HTMLAttributes, type Ref } from 'react'

type ElementProps = HTMLAttributes<HTMLElement> & {
  ref?: Ref<HTMLElement>
  [attribute: string]: unknown
}

declare module 'react' {
  // oxlint-disable-next-line typescript/no-namespace
  namespace JSX {
    interface IntrinsicElements {
      'sakuga-button': ElementProps
      'sakuga-toggle': ElementProps
      'sakuga-slider': ElementProps
      'sakuga-checkbox': ElementProps
      'sakuga-radio': ElementProps
      'sakuga-input': ElementProps
      'sakuga-tabs': ElementProps
      'sakuga-progress': ElementProps
      'sakuga-rating': ElementProps
      'sakuga-toast': ElementProps
      'sakuga-tooltip': ElementProps
    }
  }
}

/** Listens for `type` on the element for as long as it is mounted. */
export function useElementEvent<E extends HTMLElement>(
  ref: React.RefObject<E | null>,
  type: string,
  handler: (element: E, event: Event) => void,
  active = true,
) {
  const latest = useRef(handler)
  useEffect(() => {
    latest.current = handler
  })
  useEffect(() => {
    const element = ref.current
    if (!active || !element) return
    const heard = (event: Event) => latest.current(element, event)
    element.addEventListener(type, heard)
    return () => element.removeEventListener(type, heard)
  }, [ref, type, active])
}

/**
 * Keeps a property equal to `value` after every render. It is set only when it
 * differs: setting it from code jumps there without the animation.
 */
export function useElementValue<V>(
  ref: React.RefObject<HTMLElement | null>,
  property: string,
  value: V,
) {
  useEffect(() => {
    const element = ref.current as unknown as Record<string, unknown> | null
    if (element && element[property] !== value) element[property] = value
  })
}
