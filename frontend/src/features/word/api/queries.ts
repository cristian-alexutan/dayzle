// TanStack Query hooks for the Word feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay } from '../types'
import { fetchGame, sendGiveUp, sendGuess, sendHeartbeat, sendHint } from './endpoints'

const gameKey = (day: GameDay) => ['word', 'game', day]

export { errorCode } from '@/api/http'

export function useWordGameQuery(day: GameDay) {
  return useQuery({ queryKey: gameKey(day), queryFn: () => fetchGame(day) })
}

/** Send a guess. The response is the whole updated game, so it replaces the cached one. */
export function useGuessMutation(day: GameDay) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (guess: string) => sendGuess(day, guess),
    onSuccess: (game) => queryClient.setQueryData(gameKey(day), game),
  })
}

/** Take a hint. Like a guess, the response is the whole updated game. */
export function useHintMutation(day: GameDay) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => sendHint(day),
    onSuccess: (game) => queryClient.setQueryData(gameKey(day), game),
  })
}

/** Give up. The response is the finished game, so it replaces the cached one. */
export function useGiveUpMutation(day: GameDay) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => sendGiveUp(day),
    onSuccess: (game) => queryClient.setQueryData(gameKey(day), game),
  })
}

export function useWordHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay) {
  return useEarnedBadgesQuery('word', day, true)
}
