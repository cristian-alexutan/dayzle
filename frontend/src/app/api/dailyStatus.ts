// A game's daily status for its landing page: not started, in progress, or its result.
import { useQuery } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'
import { computed, toValue } from 'vue'

import type { components } from '@/api/generated/schema'
import { http } from '@/api/http'
import type { GameKey } from '@/shared/games'

/** `solved`, `score`, `duration_ms` and `guesses` are null until the game is completed. */
export type DailyStatus = components['schemas']['DailyStatus']

export const dailyStatusKey = (game: GameKey) => ['results', 'status', game, 'today']

/** Reading the status never starts the game, so it doesn't start the clock either. */
export function fetchDailyStatus(game: GameKey) {
  return http.get<DailyStatus>(`/results/${game}/today/`)
}

export function useDailyStatusQuery(game: MaybeRefOrGetter<GameKey>) {
  return useQuery({
    queryKey: computed(() => dailyStatusKey(toValue(game))),
    queryFn: () => fetchDailyStatus(toValue(game)),
    // Back from the game, the landing page shows where the player got to, not a cached status.
    refetchOnMount: 'always',
  })
}
