// TanStack Query hooks for the Stats feature.
import { useQuery } from '@tanstack/vue-query'

import { ApiError } from '@/api/http'

import { fetchBadges } from './endpoints'

/** The player's streaks and game stats (null for a guest), shared with the rest of the app. */
export { useGameStatsQuery, useStreaksQuery } from '@/api/stats'

export function useBadgesQuery() {
  return useQuery({ queryKey: ['stats', 'badges'], queryFn: fetchBadges, retry: false })
}

/** Whether a failed request means the player isn't signed in (the backend answers 401). */
export function isSignedOutError(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}
