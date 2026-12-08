// The badges a finished game earned. Every game's end-of-game screen asks for them the same way.
import { useQuery } from '@tanstack/vue-query'
import { toValue, type MaybeRefOrGetter } from 'vue'

import { ApiError, http } from './http'

export interface EarnedBadge {
  key: string
  name: string
  level: number
  levels: number[]
}

export function fetchEarnedBadges(game: string, day: string) {
  return http.get<EarnedBadge[]>(`/stats/badges/earned/${game}/${day}/`)
}

/**
 * Badges the player's finished game of this day earned. Only runs once the game is finished.
 * A guest earns none: the backend answers 401, which `signedOut` reports so the screen can
 * invite them to sign in.
 */
export function useEarnedBadgesQuery(
  game: string,
  day: string,
  finished: MaybeRefOrGetter<boolean>,
) {
  const query = useQuery({
    queryKey: ['badges', 'earned', game, day],
    queryFn: () => fetchEarnedBadges(game, day),
    enabled: () => toValue(finished),
    retry: false,
  })
  return {
    badges: () => query.data.value ?? [],
    signedOut: () => query.error.value instanceof ApiError && query.error.value.status === 401,
  }
}
