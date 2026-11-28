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
  repeat:
    'M17 3l4 4-4 4M3 11V9a2 2 0 0 1 2-2h16M7 21l-4-4 4-4M21 13v2a2 2 0 0 1-2 2H3',
  trash: 'M4 7h16M9 7V4h6v3M7 7l1 13h8l1-13M10 11v5M14 11v5',
  check: 'M5 12l4 4L19 6',
  close: 'M6 6l12 12M18 6L6 18',
  download: 'M12 3v12M7 10l5 5 5-5M4 19h16',
  left: 'M15 6l-6 6 6 6',
  right: 'M9 6l6 6-6 6',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 7v5l3 2',
  dumbbell: 'M6 7v10M3 9v6M18 7v10M21 9v6M6 12h12',
  moon: 'M20 14A8 8 0 1 1 10 4a7 7 0 0 0 10 10',
  meal: 'M4 11h16M6 11a6 6 0 0 1 12 0M12 5V3M3 17h18M5 17l1 3h12l1-3',
  protein:
    'M14 4a6 6 0 0 1 3 11c-2 1-4 0-6 2l-2 2a2 2 0 1 1-3-1 2 2 0 1 1-1-3l2-2c2-2 1-4 2-6a6 6 0 0 1 5-3',
  carbs:
    'M12 21V9M12 13c-4 0-6-2-6-5 4 0 6 2 6 5M12 13c4 0 6-2 6-5-4 0-6 2-6 5M12 9c-2-2-2-4 0-6 2 2 2 4 0 6',
  fat: 'M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11',
  target:
    'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10M12 11v2',
  star: 'M12 3l2.8 5.8 6.2.9-4.5 4.4 1 6.2-5.5-3-5.5 3 1-6.2L3 9.7l6.2-.9z',
  user: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4 21c1-5 15-5 16 0',
  info: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 11v6M12 7h.01',
  phone: 'M7 3h10v18H7zM11 18h2',
  sparkles:
    'M10 4l1.5 4.500L16 10l-4.500 1.500L10 16l-1.500-4.500L4 10l4.500-1.500zM18 15v6M15 18h6',
}

export type IconName = keyof typeof PATHS

/** An icon beside its words, for buttons and headings. */
export function IconText({
  icon,
  size = 20,
  children,
}: {
  icon: IconName
  size?: number
  children: React.ReactNode
}) {
  return (
    <span className="inline-flex items-center justify-center gap-2">
      <Icon name={icon} size={size} />
      <span>{children}</span>
    </span>
  )
}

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
