// TanStack Query hooks for the Trivia feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay } from '../types'
import { fetchGame, sendAnswer, sendGiveUp, sendHeartbeat, sendHint } from './endpoints'

const gameKey = (day: GameDay) => ['trivia', 'game', day]

export { errorCode } from '@/api/http'

export function useTriviaGameQuery(day: GameDay) {
  return useQuery({ queryKey: gameKey(day), queryFn: () => fetchGame(day) })
}

/**
 * Answer a question. The response is the whole updated quiz, so it replaces the cached one. A
 * reload already on its way is cancelled first: it started before this answer, so its response
 * would bring back the quiz without it. One that starts while the answer is on its way is
 * cancelled too, before the answer is saved.
 */
export function useAnswerMutation(day: GameDay) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey: gameKey(day) })
  return useMutation({
    mutationFn: ({ question, choice }: { question: number; choice: number }) =>
      sendAnswer(day, question, choice),
    onMutate: cancelReloads,
    onSuccess: async (game) => {
      await cancelReloads()
      queryClient.setQueryData(gameKey(day), game)
    },
  })
}

/** Take a 50/50 on the current question. Like an answer, it replaces the cached quiz. */
export function useHintMutation(day: GameDay) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey: gameKey(day) })
  return useMutation({
    mutationFn: () => sendHint(day),
    onMutate: cancelReloads,
    onSuccess: async (game) => {
      await cancelReloads()
      queryClient.setQueryData(gameKey(day), game)
    },
  })
}

/** Give up. Like an answer, it replaces the cached quiz, now finished. */
export function useGiveUpMutation(day: GameDay) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey: gameKey(day) })
  return useMutation({
    mutationFn: () => sendGiveUp(day),
    onMutate: cancelReloads,
    onSuccess: async (game) => {
      await cancelReloads()
      queryClient.setQueryData(gameKey(day), game)
    },
  })
}

export function useTriviaHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay) {
  return useEarnedBadgesQuery('trivia', day, true)
}
