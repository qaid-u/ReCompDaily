import { useCallback, useEffect, useRef, useState } from 'react'

export type Loaded<T> =
  { status: 'loading' } | { status: 'error' } | { status: 'ready'; data: T }

/** Pass a function declared outside the component, so that it never changes. */
export function useLoad<T>(load: () => Promise<T>) {
  const [state, setState] = useState<Loaded<T>>({ status: 'loading' })
  const latest = useRef(0)

  const read = useCallback(() => {
    const call = ++latest.current
    load().then(
      (data) => {
        if (call === latest.current) setState({ status: 'ready', data })
      },
      () => {
        if (call === latest.current) setState({ status: 'error' })
      },
    )
  }, [load])

  useEffect(read, [read])

  // Old data is dropped first, so that it is never shown as current (AC-015).
  const reload = useCallback(() => {
    setState({ status: 'loading' })
    read()
  }, [read])

  return { state, reload }
}
