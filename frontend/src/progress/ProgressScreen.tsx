import { getProgress } from '../api'
import Icon, { IconText } from '../icons'
import { LoadError, Loading, PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import LevelBar from './LevelBar'
import { BADGES, badgeName } from './labels'
import { days, streakText } from './streak'

export default function ProgressScreen() {
  const { state, reload } = useLoad(getProgress)

  return (
    <>
      <PageTitle icon="progress">Progress</PageTitle>
      {state.status === 'loading' && <Loading />}
      {state.status === 'error' && <LoadError onRetry={reload} />}
      {state.status === 'ready' && (
        <>
          <section aria-label="Level and streak" className="hero-card mt-4">
            <LevelBar progress={state.data} />
            <p className="mt-3 flex items-center gap-2 font-extrabold">
              <Icon name="flame" />
              {streakText(state.data)}
            </p>
            <p className="text-sm text-(--rc-text-muted)">
              Best streak: {days(state.data.streak.best)}. Days logged:{' '}
              {state.data.days_logged}.
            </p>
          </section>

          <h2 className="mt-6 text-xl">
            <IconText icon="badge">Badges</IconText>
          </h2>
          <ul className="mt-2 grid grid-cols-2 gap-3 max-[340px]:grid-cols-1">
            {state.data.badges.map((badge) => (
              <li
                key={badge.id}
                className={`card ${badge.earned ? 'bg-(--rc-accent)!' : 'border-dashed'}`}
              >
                <Icon name={badge.earned ? 'badge' : 'lock'} size={32} />
                <h3 className="mt-1">{badgeName(badge.id)}</h3>
                <p className="text-sm">{BADGES[badge.id]?.how}</p>
                <p className="mt-1 text-sm font-extrabold">
                  {badge.earned
                    ? 'Earned'
                    : `Locked: ${badge.progress} of ${badge.goal}`}
                </p>
              </li>
            ))}
          </ul>
        </>
      )}

      <h2 className="mt-6 text-xl">
        <IconText icon="info">How it works</IconText>
      </h2>
      <p className="text-sm">Meal star ratings earn no XP.</p>
      <ul className="mt-2 list-disc space-y-1 pl-5">
        <li>20 XP for each day with a meal logged. Extra meals add none.</li>
        <li>
          10 XP for each value on target, counted after the day ends: calories
          90–110%, protein 90–130%, carbs and fat 80–120%.
        </li>
        <li>Eating less than a range earns nothing for that value.</li>
        <li>A new level every 200 XP.</li>
        <li>
          Everything is worked out from your records, so editing or removing a
          meal, or changing targets today, can change it.
        </li>
      </ul>
      <p className="card mt-3 bg-(--rc-surface-alt)! text-sm">
        Meal values are estimates. Points are for motivation, not advice. If
        tracking or scores make eating feel stressful, take a break and talk to
        a health professional.
      </p>
    </>
  )
}
