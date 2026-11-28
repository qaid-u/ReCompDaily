// Names for the badges in backend/app/progress/service.py.
export const BADGES: Record<string, { name: string; how: string }> = {
  first_meal: { name: 'First bite', how: 'Log your first meal.' },
  streak_3: { name: '3-day streak', how: 'Log meals 3 days in a row.' },
  streak_7: { name: '7-day streak', how: 'Log meals 7 days in a row.' },
  streak_30: { name: '30-day streak', how: 'Log meals 30 days in a row.' },
  protein_day: {
    name: 'Protein day',
    how: 'End a day with protein on target.',
  },
  full_day: {
    name: 'Full house',
    how: 'End a day with all four values on target.',
  },
  full_days_10: { name: 'Ten full houses', how: 'Have 10 such days.' },
}

export const badgeName = (id: string) => BADGES[id]?.name ?? id
