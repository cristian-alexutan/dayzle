// The signed-in player's streaks. Several features show them (the home page, the profile and
// every game's result), so the request and its cache live here, next to the HTTP client.
import { useQuery } from '@tanstack/vue-query'

import type { components } from './generated/schema'
import { ApiError, http } from './http'

export type Streak = components['schemas']['Streak']
export type Streaks = components['schemas']['Streaks']
/** A game's key, as the backend names it. */
export type GameKey = keyof Streaks['games']

export const streaksKey = ['stats', 'streaks'] as const

/** Only signed-in players have streaks: a guest's 403 means "no streaks", not an error. */
export async function fetchStreaks(): Promise<Streaks | null> {
  try {
    return await http.get<Streaks>('/stats/streaks/')
  } catch (error) {
    if (error instanceof ApiError && error.status === 403) return null
    throw error
  }
}

/**
 * The player's streaks: `null` for a guest. Loaded again whenever a screen showing them opens,
 * so a game finished since then is counted, and dropped on sign-in and sign-out with every
 * other cached query.
 */
export function useStreaksQuery() {
  return useQuery({ queryKey: streaksKey, queryFn: fetchStreaks })
}
