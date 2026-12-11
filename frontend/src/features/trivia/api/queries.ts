// TanStack Query hooks for the Trivia feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useGameStreakQuery } from '@/api/stats'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay, TriviaBoardGame } from '../types'
import {
  fetchGame,
  fetchPractice,
  sendAnswer,
  sendGiveUp,
  sendHeartbeat,
  sendHint,
  sendPracticeAnswer,
  sendPracticeGiveUp,
  sendPracticeHint,
  startPractice,
} from './endpoints'

const gameKey = (day: GameDay) => ['trivia', 'game', day]
const practiceKey = ['trivia', 'practice']

type AnswerInput = { question: number; choice: number }

export { errorCode } from '@/api/http'

export function useTriviaGameQuery(day: GameDay) {
  return useQuery({ queryKey: gameKey(day), queryFn: () => fetchGame(day) })
}

export function usePracticeQuery() {
  return useQuery({ queryKey: practiceKey, queryFn: fetchPractice })
}

/**
 * The response is the whole updated quiz, so it replaces the cached one. A reload already on
 * its way is cancelled first: it started before this change, so its response would bring back
 * the quiz without it. One that starts while the change is on its way is cancelled too, before
 * the response is saved.
 */
function useQuizMutation<Input>(
  queryKey: readonly unknown[],
  send: (input: Input) => Promise<TriviaBoardGame>,
) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey })
  return useMutation({
    mutationFn: send,
    onMutate: cancelReloads,
    onSuccess: async (game) => {
      await cancelReloads()
      queryClient.setQueryData(queryKey, game)
    },
  })
}

/** Answer a question. */
export function useAnswerMutation(day: GameDay) {
  return useQuizMutation(gameKey(day), ({ question, choice }: AnswerInput) =>
    sendAnswer(day, question, choice),
  )
}

/** Take a 50/50 on the current question. Like an answer, it replaces the cached quiz. */
export function useHintMutation(day: GameDay) {
  return useQuizMutation(gameKey(day), () => sendHint(day))
}

export function usePracticeAnswerMutation() {
  return useQuizMutation(practiceKey, ({ question, choice }: AnswerInput) =>
    sendPracticeAnswer(question, choice),
  )
}

export function usePracticeHintMutation() {
  return useQuizMutation(practiceKey, () => sendPracticeHint())
}

/** Start a practice quiz with new questions, finished or not. */
export function useNewPracticeMutation() {
  return useQuizMutation(practiceKey, () => startPractice())
}

/** Give up. Like an answer, it replaces the cached quiz, now finished. */
export function useGiveUpMutation(day: GameDay) {
  return useQuizMutation(gameKey(day), () => sendGiveUp(day))
}

export function usePracticeGiveUpMutation() {
  return useQuizMutation(practiceKey, () => sendPracticeGiveUp())
}

export function useTriviaHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay, enabled: MaybeRefOrGetter<boolean> = true) {
  return useEarnedBadgesQuery('trivia', day, enabled)
}

/** This game's streak, for its end-of-game screen (null for a guest). */
export function useGameStreak(enabled: MaybeRefOrGetter<boolean> = true) {
  return useGameStreakQuery('trivia', enabled)
}
