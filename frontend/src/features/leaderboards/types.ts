// Types of the Leaderboards feature.
import type { components } from '@/api/generated/schema'

/** A game's leaderboard for today: the top players and the viewer's own row (`me`). */
export type Leaderboard = components['schemas']['Leaderboard']
/** One ranked player. `is_me` marks the viewer; player ids are never sent. */
export type LeaderboardRow = components['schemas']['LeaderboardRow']
export type GameKey = components['schemas']['GameEnum']

/** Global: every signed-in player. Friends: the player and their friends. */
export type Scope = 'global' | 'friends'

export const GAMES: readonly GameKey[] = ['word', 'logic', 'math', 'trivia', 'geo', 'between']
