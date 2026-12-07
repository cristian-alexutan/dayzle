// TanStack Query hooks for the Math feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay, MathBoardGame, StepInput } from '../types'
import {
  fetchGame,
  fetchPractice,
  requestHint,
  requestPracticeHint,
  saveProgress,
  savePracticeProgress,
  sendGiveUp,
  sendHeartbeat,
  sendPracticeGiveUp,
  startPractice,
  submitGame,
  submitPractice,
} from './endpoints'

const gameKey = (day: GameDay) => ['math', 'game', day]
const practiceKey = ['math', 'practice']

export { errorCode } from '@/api/http'

export function useMathGameQuery(day: GameDay) {
  return useQuery({ queryKey: gameKey(day), queryFn: () => fetchGame(day) })
}

export function usePracticeQuery() {
  return useQuery({ queryKey: practiceKey, queryFn: fetchPractice })
}

/**
 * Every response is the whole updated board, so it replaces the cached one. A reload already on
 * its way is cancelled first: it started before this change, so its answer would bring back
 * the older board after this one is saved. One that starts while the steps are on their way is
 * cancelled too, before the answer is saved.
 */
function useBoardMutation<Input, Output>(
  queryKey: readonly unknown[],
  send: (input: Input) => Promise<Output>,
  boardOf: (output: Output) => MathBoardGame,
) {
  const queryClient = useQueryClient()
  const cancelReloads = () => queryClient.cancelQueries({ queryKey })
  return useMutation({
    mutationFn: send,
    onMutate: cancelReloads,
    onSuccess: async (output) => {
      await cancelReloads()
      queryClient.setQueryData(queryKey, boardOf(output))
    },
  })
}

const itself = (board: MathBoardGame) => board

/** Reveal the next step of the solution. The response is the board, with the step in it. */
export function useHintMutation(day: GameDay) {
  return useBoardMutation(gameKey(day), () => requestHint(day), itself)
}

/**
 * Save the board after a step, undo or reset. A step that reaches the target finishes the
 * game: the response then has `status: 'completed'`, with the score and the solution.
 */
export function useSaveProgressMutation(day: GameDay) {
  return useBoardMutation(gameKey(day), (steps: StepInput[]) => saveProgress(day, steps), itself)
}

/** Finish the game with the closest number so far. */
export function useSubmitMutation(day: GameDay) {
  return useBoardMutation(gameKey(day), (steps: StepInput[]) => submitGame(day, steps), itself)
}

export function usePracticeHintMutation() {
  return useBoardMutation(practiceKey, () => requestPracticeHint(), itself)
}

export function usePracticeSaveMutation() {
  return useBoardMutation(practiceKey, savePracticeProgress, itself)
}

export function usePracticeSubmitMutation() {
  return useBoardMutation(practiceKey, submitPractice, itself)
}

/** Start a practice with a new puzzle, finished or not. */
export function useNewPracticeMutation() {
  return useBoardMutation(practiceKey, startPractice, itself)
}

/** Give up. Like a step, it cancels reloads on their way and replaces the cached board. */
export function useGiveUpMutation(day: GameDay) {
  return useBoardMutation(gameKey(day), () => sendGiveUp(day), itself)
}

export function usePracticeGiveUpMutation() {
  return useBoardMutation(practiceKey, sendPracticeGiveUp, itself)
}

/** Count thinking time as active: a heartbeat every 15 s while `active` and the page is visible. */
export function useMathHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay, enabled: MaybeRefOrGetter<boolean> = true) {
  return useEarnedBadgesQuery('math', day, enabled)
}
