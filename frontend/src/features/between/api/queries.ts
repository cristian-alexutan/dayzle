// TanStack Query hooks for the Between feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useGameStreakQuery } from '@/api/stats'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay } from '../types'
import {
  fetchGame,
  fetchPractice,
  sendGiveUp,
  sendGuess,
  sendHeartbeat,
  sendHint,
  sendPracticeGiveUp,
  sendPracticeGuess,
  sendPracticeHint,
  startPractice,
} from './endpoints'

const gameKey = (day: GameDay) => ['between', 'game', day]
const practiceKey = ['between', 'practice']

export { errorCode } from '@/api/http'

export function useBetweenGameQuery(day: GameDay) {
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

export function useBetweenHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay, enabled: MaybeRefOrGetter<boolean> = true) {
  return useEarnedBadgesQuery('between', day, enabled)
}

export function usePracticeQuery() {
  return useQuery({ queryKey: practiceKey, queryFn: fetchPractice })
}

export function usePracticeGuessMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (guess: string) => sendPracticeGuess(guess),
    onSuccess: (practice) => queryClient.setQueryData(practiceKey, practice),
  })
}

export function usePracticeHintMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: sendPracticeHint,
    onSuccess: (practice) => queryClient.setQueryData(practiceKey, practice),
  })
}

export function usePracticeGiveUpMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: sendPracticeGiveUp,
    onSuccess: (practice) => queryClient.setQueryData(practiceKey, practice),
  })
}

/** Start a practice with another secret, finished or not. */
export function useNewPracticeMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: startPractice,
    onSuccess: async (practice) => {
      await queryClient.cancelQueries({ queryKey: practiceKey })
      queryClient.setQueryData(practiceKey, practice)
    },
  })
}

/** This game's streak, for its end-of-game screen (null for a guest). */
export function useGameStreak(enabled: MaybeRefOrGetter<boolean> = true) {
  return useGameStreakQuery('between', enabled)
}
