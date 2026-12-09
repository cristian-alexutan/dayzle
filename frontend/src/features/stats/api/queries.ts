// TanStack Query hooks for the Stats feature.
import { useQuery } from '@tanstack/vue-query'

import { ApiError } from '@/api/http'

import { fetchBadges } from './endpoints'

export function useBadgesQuery() {
  return useQuery({ queryKey: ['stats', 'badges'], queryFn: fetchBadges, retry: false })
}

/** Whether a failed request means the player isn't signed in (the backend answers 401). */
export function isSignedOutError(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}
