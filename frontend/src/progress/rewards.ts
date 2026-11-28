// What has been won since this page was opened. Nothing is stored: the first read
// only sets the starting point, so opening the app never celebrates.
import { useEffect, useState } from 'react'
import type { Progress } from '../api'
import { badgeName } from './labels'

let seen: { level: number; badges: string[] } | null = null

const earned = (progress: Progress) =>
  progress.badges.filter((badge) => badge.earned).map((badge) => badge.id)

function wonSinceSeen(progress: Progress): string[] {
  if (!seen) return []
  const { level, badges } = seen
  const won = earned(progress)
    .filter((id) => !badges.includes(id))
    .map((id) => `New badge: ${badgeName(id)}`)
  if (progress.level > level) won.unshift(`You reached level ${progress.level}`)
  return won
}

/** For a component that is mounted anew for each read of the progress. */
export function useNewRewards(progress: Progress) {
  const [won] = useState(() => wonSinceSeen(progress))
  useEffect(() => {
    seen = { level: progress.level, badges: earned(progress) }
  }, [progress])
  return won
}
