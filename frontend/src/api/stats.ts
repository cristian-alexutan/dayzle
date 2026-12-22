// The signed-in player's streaks and game stats. Several features show them (the home page,
// the profile and every game's result), so the requests and their cache live here, next to
// the HTTP client.
import { useQuery } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import type { components } from './generated/schema'
import { ApiError, http } from './http'

export type Streak = components['schemas']['Streak']
export type Streaks = components['schemas']['Streaks']
/** A game's key, as the backend names it. */
export type GameKey = keyof Streaks['games']

export type GameStats = components['schemas']['GameStats']

export const streaksKey = ['stats', 'streaks'] as const
export const gameStatsKey = ['stats', 'games'] as const

/** Only signed-in players have streaks and stats: a guest's 401 means "none", not an error. */
async function getSignedIn<T>(path: string): Promise<T | null> {
  try {
    return await http.get<T>(path)
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null
    throw error
  }
}

export function fetchStreaks(): Promise<Streaks | null> {
  return getSignedIn<Streaks>('/stats/streaks/')
}

export function fetchGameStats(): Promise<GameStats | null> {
  return getSignedIn<GameStats>('/stats/games/')
}

/**
 * The player's streaks: `null` for a guest. Loaded again whenever a screen showing them opens,
 * so a game finished since then is counted, and dropped on sign-in and sign-out with every
 * other cached query.
 */
export function useStreaksQuery(enabled: MaybeRefOrGetter<boolean> = true) {
  return useQuery({ queryKey: streaksKey, queryFn: fetchStreaks, enabled: () => toValue(enabled) })
}

/** The player's stats for all five games: `null` for a guest. Loaded like the streaks. */
export function useGameStatsQuery() {
  return useQuery({ queryKey: gameStatsKey, queryFn: fetchGameStats })
}

/**
 * One game's streak, for its end-of-game screen: `null` for a guest, `undefined` until loaded.
 * Streaks cached before the game was finished don't count it yet, so the screen loads them
 * again and shows only what it loaded. Off (`enabled` false) for a practice game.
 */
export function useGameStreakQuery(game: GameKey, enabled: MaybeRefOrGetter<boolean> = true) {
  const query = useQuery({
    queryKey: streaksKey,
    queryFn: fetchStreaks,
    refetchOnMount: 'always',
    enabled: () => toValue(enabled),
  })
  return computed(() => {
    const data = query.data.value
    if (!query.isFetchedAfterMount.value || data === undefined) return undefined
    return data?.games[game] ?? null
  })
}
