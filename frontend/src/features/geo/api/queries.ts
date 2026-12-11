// TanStack Query hooks for the GeoGuesser feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useGameStreakQuery } from '@/api/stats'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay, GeoPractice, GuessInput, RegionKey } from '../types'
import {
  fetchGame,
  fetchPractice,
  fetchRegions,
  sendGiveUp,
  sendGuess,
  sendHeartbeat,
  sendHint,
  sendPracticeGiveUp,
  sendPracticeGuess,
  sendPracticeHint,
  startPractice,
} from './endpoints'

const gameKey = (day: GameDay, region: RegionKey) => ['geo', 'game', day, region ?? 'default']
const practiceKey = ['geo', 'practice']

export { errorCode, errorDetails } from '@/api/http'

/** The regions players can choose, loaded only while `enabled`. */
export function useRegionsQuery(enabled: MaybeRefOrGetter<boolean> = true) {
  return useQuery({
    queryKey: ['geo', 'regions'],
    queryFn: fetchRegions,
    enabled: computed(() => toValue(enabled)),
  })
}

/** The player's game in `region` (the default region when undefined); reloads when it changes. */
export function useGeoGameQuery(day: GameDay, region?: MaybeRefOrGetter<RegionKey>) {
  return useQuery({
    queryKey: computed(() => gameKey(day, toValue(region))),
    queryFn: () => fetchGame(day, toValue(region)),
  })
}

/**
 * Guess the current round. The response is the whole updated game, with the guessed round's
 * location in `results` and the next panorama, so it replaces the cached one. The fifth guess
 * comes back with `status: 'completed'`, the score and the time.
 *
 * A reload of the game that is running when the guess is sent, or starts while it is on its way,
 * is cancelled: finishing afterwards, it would bring back the round just guessed, and the next
 * guess would be refused.
 */
/** Take the round's hint. Like a guess, it replaces the cached game. */
export function useHintMutation(day: GameDay, region?: MaybeRefOrGetter<RegionKey>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => sendHint(day, toValue(region)),
    onMutate: () => {
      const key = gameKey(day, toValue(region))
      return queryClient.cancelQueries({ queryKey: key }).then(() => ({ key }))
    },
    onSuccess: async (game, _input, context) => {
      const key = context?.key ?? gameKey(day, toValue(region))
      await queryClient.cancelQueries({ queryKey: key })
      queryClient.setQueryData(key, game)
    },
  })
}

export function useGuessMutation(day: GameDay, region?: MaybeRefOrGetter<RegionKey>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: GuessInput) => sendGuess(day, input, toValue(region)),
    onMutate: () => {
      const key = gameKey(day, toValue(region))
      return queryClient.cancelQueries({ queryKey: key }).then(() => ({ key }))
    },
    onSuccess: async (game, _input, context) => {
      // The key the guess was sent with, even if the region changed meanwhile.
      const key = context?.key ?? gameKey(day, toValue(region))
      await queryClient.cancelQueries({ queryKey: key })
      queryClient.setQueryData(key, game)
    },
  })
}

/** Give up. Like a guess, it replaces the cached game, now finished. */
export function useGiveUpMutation(day: GameDay, region?: MaybeRefOrGetter<RegionKey>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => sendGiveUp(day, toValue(region)),
    onMutate: () => {
      const key = gameKey(day, toValue(region))
      return queryClient.cancelQueries({ queryKey: key }).then(() => ({ key }))
    },
    onSuccess: async (game, _input, context) => {
      const key = context?.key ?? gameKey(day, toValue(region))
      await queryClient.cancelQueries({ queryKey: key })
      queryClient.setQueryData(key, game)
    },
  })
}

export function usePracticeQuery() {
  return useQuery({ queryKey: practiceKey, queryFn: fetchPractice })
}

/**
 * Every practice response is the whole game, so it replaces the cached one; reloads on their
 * way are cancelled first, as for the daily game.
 */
function usePracticeMutation<Input>(send: (input: Input) => Promise<GeoPractice>) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey: practiceKey })
  return useMutation({
    mutationFn: send,
    onMutate: cancelReloads,
    onSuccess: async (game) => {
      await cancelReloads()
      queryClient.setQueryData(practiceKey, game)
    },
  })
}

export function usePracticeGuessMutation() {
  return usePracticeMutation((input: GuessInput) => sendPracticeGuess(input))
}

export function usePracticeHintMutation() {
  return usePracticeMutation(() => sendPracticeHint())
}

export function usePracticeGiveUpMutation() {
  return usePracticeMutation(() => sendPracticeGiveUp())
}

/** Start a practice game in a region (the last one's when undefined), finished or not. */
export function useNewPracticeMutation() {
  return usePracticeMutation((region: RegionKey) => startPractice(region))
}

/** Count looking around as active: a heartbeat every 15 s while `active` and the page is visible. */
export function useGeoHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay, enabled: MaybeRefOrGetter<boolean> = true) {
  return useEarnedBadgesQuery('geo', day, enabled)
}

/** This game's streak, for its end-of-game screen (null for a guest). */
export function useGameStreak(enabled: MaybeRefOrGetter<boolean> = true) {
  return useGameStreakQuery('geo', enabled)
}
