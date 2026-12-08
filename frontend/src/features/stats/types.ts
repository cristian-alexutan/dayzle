// Types of the Stats (profile, streaks, badges) feature.
export type { GameKey, GameStats, Streak, Streaks } from '@/api/stats'

/** The games in the order the app lists them. */
export const GAME_KEYS = ['word', 'logic', 'math', 'trivia', 'geo'] as const
