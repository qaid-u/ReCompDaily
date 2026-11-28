// States shared by the screens (PRD §10).

/** Static blocks, never zeros. */
export function Loading() {
  return (
    <div role="status" className="mt-4 space-y-3">
      <span className="sr-only">Loading</span>
      {[1, 2, 3].map((block) => (
        <div key={block} className="h-11 rounded bg-(--rc-surface-alt)" />
      ))}
    </div>
  )
}

export function LoadError({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="mt-4">
      <ErrorText>Could not load. Check that the app is running.</ErrorText>
      <button type="button" className="button mt-3" onClick={onRetry}>
        Retry
      </button>
    </div>
  )
}

/** Errors have an icon and words, never colour alone. */
export function ErrorText({
  children,
  id,
}: {
  children: React.ReactNode
  id?: string
}) {
  return (
    <p id={id} className="text-(--rc-danger)">
      <span aria-hidden="true">⚠ </span>
      {children}
    </p>
  )
}
