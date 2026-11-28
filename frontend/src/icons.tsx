// Line icons from the Figma design. Decoration only: words always go with them.
const PATHS = {
  today: 'M4 7h16v13H4zM8 3v7M16 3v7M4 11h16',
  progress: 'M4 19V5M4 19h16M7 15l4-4 3 2 5-6',
  settings:
    'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
  plus: 'M12 5v14M5 12h14',
  history: 'M4 5v5h5M5 10a8 8 0 1 1 1 7M12 7v5l3 2',
  weight: 'M3 6h18v14H3zM8 11a4 4 0 0 1 8 0M12 11l2-2',
  edit: 'M4 20l4-1 11-11-3-3L5 16zM14 7l3 3',
  flame:
    'M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-4 2-6 2 1 3 2 3 4 2-2 2-5 1-9z',
  badge: 'M12 3a6 6 0 1 0 0 12 6 6 0 0 0 0-12M9 14l-2 7 5-3 5 3-2-7',
  lock: 'M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3',
}

export type IconName = keyof typeof PATHS

export default function Icon({
  name,
  size = 24,
}: {
  name: IconName
  size?: number
}) {
  return (
    <svg
      aria-hidden="true"
      className="shrink-0"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={PATHS[name]} />
    </svg>
  )
}
