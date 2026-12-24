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

// How a finished day is told, for the home cards and the landing pages, so both read the same
// result. The numbers are the backend's (each game's `rules.py`); keep them in step.
/** The most tries of the games told by the tries they took. */
const MAX_TRIES: Partial<Record<GameKey, number>> = { word: 6, between: 10 }
/** The best score of the games scored out of a fixed maximum (Trivia's in questions). */
export const MAX_SCORE: Partial<Record<GameKey, number>> = { math: 1000, trivia: 5, geo: 5000 }
/** Trivia stores half points (a hinted answer is worth half a point). */
const TRIVIA_SCALE = 2

export interface DailyResult {
  outcome: 'gaveUp' | 'solved' | 'notSolved'
  /** Cuvântăl and Printre cuvinte only, when solved: the tries it took. Otherwise null. */
  tries: number | null
  /** The most tries, for the games told by their tries. Otherwise null. */
  maxTries: number | null
  /** The score as shown (Trivia's in questions, halves included). Null for games with tries. */
  score: number | null
  /** The best score possible, for the games that have one. */
  max: number | null
}

/** A completed day's result, ready to be told. */
export function dailyResult(game: GameKey, status: DailyStatus): DailyResult {
  const outcome = status.given_up ? 'gaveUp' : status.solved ? 'solved' : 'notSolved'
  const maxTries = MAX_TRIES[game] ?? null
  if (maxTries !== null) {
    const tries = status.solved ? status.guesses : null
    return { outcome, tries, maxTries, score: null, max: null }
  }
  const raw = status.score ?? 0
  return {
    outcome,
    tries: null,
    maxTries: null,
    score: game === 'trivia' ? raw / TRIVIA_SCALE : raw,
    max: MAX_SCORE[game] ?? null,
  }
}
