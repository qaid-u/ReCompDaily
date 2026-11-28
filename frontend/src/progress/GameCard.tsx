// The short game summary on Today.
import type { Progress } from '../api'
import Icon from '../icons'
import Confetti from './Confetti'
import LevelBar from './LevelBar'
import { useNewRewards } from './rewards'
import { streakText } from './streak'

export default function GameCard({ progress }: { progress: Progress }) {
  const won = useNewRewards(progress)
  return (
    <section aria-label="Your progress" className="hero-card mt-3">
      <p className="flex items-center gap-2 font-extrabold">
        <Icon name="flame" />
        {streakText(progress)}
      </p>
      <div className="mt-3">
        <LevelBar progress={progress} />
      </div>
      <a href="#progress" className="inline-block min-h-11 py-2 underline">
        See badges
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
