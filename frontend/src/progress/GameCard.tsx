// The short game summary on Today. The whole strip opens the Progress screen.
import type { Progress } from '../api'
import Icon from '../icons'
import Confetti from './Confetti'
import { useNewRewards } from './rewards'
import { streakText } from './streak'

export default function GameCard({ progress }: { progress: Progress }) {
  const won = useNewRewards(progress)
  const { level, level_xp, level_size } = progress
  return (
    <section aria-label="Your progress" className="mt-3">
      <a href="#progress" className="card block py-3 active:scale-[0.99]">
        <span className="flex items-center gap-2 font-extrabold">
          <Icon name="flame" />
          {streakText(progress)}
        </span>
        <span className="mt-1 flex items-baseline justify-between gap-2 text-sm">
          <strong>Level {level}</strong>
          <span>
            {level_size - level_xp} XP to level {level + 1}
          </span>
        </span>
        <span className="meter mt-1 block h-3!" aria-hidden="true">
          <span style={{ width: `${(level_xp / level_size) * 100}%` }} />
        </span>
        <span className="mt-1 block text-right text-sm underline">
          Progress and badges
        </span>
      </a>
      <div role="status">
        {won.map((reward) => (
          <p key={reward} className="flex items-center gap-2 font-extrabold">
            <Icon name="badge" />
            {reward}
          </p>
        ))}
      </div>
      {won.length > 0 && <Confetti />}
    </section>
  )
}
