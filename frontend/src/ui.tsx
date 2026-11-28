// States shared by the screens (PRD §10).
import Icon, { type IconName } from './icons'

export function PageTitle({
  icon,
  children,
}: {
  icon: IconName
  children: React.ReactNode
}) {
  return (
    <h1 className="flex items-center gap-2.5 text-[28px] leading-9">
      <span className="grid size-10 place-items-center rounded-xl border-2 border-(--rc-border) bg-(--rc-accent) shadow-[3px_3px_0_var(--rc-border)]">
        <Icon name={icon} />
      </span>
      {children}
    </h1>
  )
}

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
