// TanStack Query hooks for the Leaderboards feature.
import { useQuery } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import type { GameKey } from '../types'
import { fetchLeaderboard } from './endpoints'

/** Today's global leaderboard of a game; loads again when the game changes. */
export function useLeaderboardQuery(game: MaybeRefOrGetter<GameKey>) {
  return useQuery({
    queryKey: computed(() => ['leaderboards', toValue(game), 'today']),
    queryFn: () => fetchLeaderboard(toValue(game)),
  })
}
