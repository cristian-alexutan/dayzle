// Types of the Stats feature: badges, streaks and game stats.
export type { GameKey, GameStats, Streak, Streaks } from '@/api/stats'

/** The games in the order the app lists them. */
export const GAME_KEYS = ['word', 'logic', 'math', 'trivia', 'geo', 'between'] as const

/** A badge as the player sees it: its rule, and whether and how far they have earned it. */
export interface BadgeStatus {
  key: string
  name: string
  rule: string
  /** Thresholds of a badge with levels (for example 7, 30, 100); empty for a one-level badge. */
  levels: number[]
  earned: boolean
  /** The level reached; 0 when not earned yet. */
  level: number
  awarded_at: string | null
}
