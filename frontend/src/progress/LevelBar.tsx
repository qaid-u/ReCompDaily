import type { Progress } from '../api'

export default function LevelBar({ progress }: { progress: Progress }) {
  const { level, level_xp, level_size, xp } = progress
  return (
    <>
      <p className="flex items-baseline justify-between gap-2">
        <strong className="text-lg">Level {level}</strong>
        <span className="text-sm">{xp} XP in total</span>
      </p>
      <div className="meter mt-1" aria-hidden="true">
        <span style={{ width: `${(level_xp / level_size) * 100}%` }} />
      </div>
      <p className="mt-1 text-sm text-(--rc-text-muted)">
        {level_size - level_xp} XP to level {level + 1}
      </p>
    </>
  )
}
