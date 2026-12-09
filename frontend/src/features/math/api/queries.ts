// TanStack Query hooks for the Math feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay, MathGame, StepInput } from '../types'
import {
  fetchGame,
  requestHint,
  saveProgress,
  sendGiveUp,
  sendHeartbeat,
  submitGame,
} from './endpoints'

const gameKey = (day: GameDay) => ['math', 'game', day]

export { errorCode } from '@/api/http'

export function useMathGameQuery(day: GameDay) {
  return useQuery({ queryKey: gameKey(day), queryFn: () => fetchGame(day) })
}

/**
 * Every response is the whole updated board, so it replaces the cached one. A reload already on
 * its way is cancelled first: it started before this change, so its answer would bring back
 * the older board after this one is saved. One that starts while the steps are on their way is
 * cancelled too, before the answer is saved.
 */
function useBoardMutation(
  day: GameDay,
  send: (day: GameDay, steps: StepInput[]) => Promise<MathGame>,
) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey: gameKey(day) })
  return useMutation({
    mutationFn: (steps: StepInput[]) => send(day, steps),
    onMutate: cancelReloads,
    onSuccess: async (game) => {
      await cancelReloads()
      queryClient.setQueryData(gameKey(day), game)
    },
  })
}

/** Reveal the next step of the solution. The response is the board, with the step in it. */
export function useHintMutation(day: GameDay) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey: gameKey(day) })
  return useMutation({
    mutationFn: () => requestHint(day),
    onMutate: cancelReloads,
    onSuccess: async (game) => {
      await cancelReloads()
      queryClient.setQueryData(gameKey(day), game)
    },
  })
}

/**
 * Save the board after a step, undo or reset. A step that reaches the target finishes the
 * game: the response then has `status: 'completed'`, with the score and the solution.
 */
export function useSaveProgressMutation(day: GameDay) {
  return useBoardMutation(day, saveProgress)
}

/** Finish the game with the closest number so far. */
export function useSubmitMutation(day: GameDay) {
  return useBoardMutation(day, submitGame)
}

/** Give up. Like a step, it cancels reloads on their way and replaces the cached board. */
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

/** Count thinking time as active: a heartbeat every 15 s while `active` and the page is visible. */
export function useMathHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay) {
  return useEarnedBadgesQuery('math', day, true)
}
