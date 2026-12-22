// A game's daily status for its landing page and the home page: not started, in progress, or
// its result.
import { useQueries, useQuery } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'
import { computed, toValue } from 'vue'

import type { components } from '@/api/generated/schema'
import { http } from '@/api/http'
import { GAME_KEYS, type GameKey } from '@/shared/games'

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

/**
 * Every game's daily status, for the home page: one query per game, in `GAME_KEYS` order. A
 * game whose status hasn't loaded (or can't) is `undefined`.
 */
export function useDailyStatusesQuery() {
  return useQueries({
    queries: GAME_KEYS.map((game) => ({
      queryKey: dailyStatusKey(game),
      queryFn: () => fetchDailyStatus(game),
      refetchOnMount: 'always' as const,
    })),
    combine: (results) =>
      Object.fromEntries(GAME_KEYS.map((game, index) => [game, results[index]?.data])) as Record<
        GameKey,
        DailyStatus | undefined
      >,
  })
}
