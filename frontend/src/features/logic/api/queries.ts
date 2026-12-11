// TanStack Query hooks for the Logic feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useGameStreakQuery } from '@/api/stats'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import { withChange } from '../board'
import type { Cell, CellChange, CellResult, GameDay, LogicBoardGame, PracticeSize } from '../types'
import {
  clearBoard,
  clearPractice,
  fetchGame,
  fetchPractice,
  sendGiveUp,
  sendHeartbeat,
  sendHint,
  sendPracticeGiveUp,
  sendPracticeHeartbeat,
  sendPracticeHint,
  setCell,
  setPracticeCell,
  startPractice,
} from './endpoints'

export { errorCode } from '@/api/http'

/** Where a board comes from and goes to: the daily game of a day, or the player's practice. */
export interface LogicSource {
  name: string
  fetch: () => Promise<LogicBoardGame>
  setCell: (change: CellChange) => Promise<CellResult>
  clear: () => Promise<LogicBoardGame>
  hint: () => Promise<LogicBoardGame>
  giveUp: () => Promise<LogicBoardGame>
  heartbeat: () => Promise<void>
}

export function dailySource(day: GameDay): LogicSource {
  return {
    name: day,
    fetch: () => fetchGame(day),
    setCell: (change) => setCell(day, change),
    clear: () => clearBoard(day),
    hint: () => sendHint(day),
    giveUp: () => sendGiveUp(day),
    heartbeat: () => sendHeartbeat(day),
  }
}

export const practiceSource: LogicSource = {
  name: 'practice',
  fetch: fetchPractice,
  setCell: setPracticeCell,
  clear: clearPractice,
  hint: sendPracticeHint,
  giveUp: sendPracticeGiveUp,
  heartbeat: sendPracticeHeartbeat,
}

const gameKey = (source: LogicSource) => ['logic', 'game', source.name]
const boardKey = (source: LogicSource) => ['logic', 'board', source.name]

/** The game. With `enabled` false it isn't fetched yet, so the clock doesn't start. */
export function useLogicGameQuery(source: LogicSource, enabled: MaybeRefOrGetter<boolean> = true) {
  return useQuery({
    queryKey: gameKey(source),
    queryFn: source.fetch,
    enabled: computed(() => toValue(enabled)),
  })
}

interface BoardCallbacks {
  /** A new sun broke a rule: the server didn't keep it, and counted a mistake. */
  onRejected?: (cell: Cell, conflicts: Cell[]) => void
  onError?: (error: unknown) => void
}

/**
 * Changes to the board (cells and clearing) are sent one at a time, in the order the player
 * made them, and shown right away. Each response holds the whole board; it only replaces the
 * cached one when no newer change is still waiting, so the screen never goes back in time.
 */
function useBoardMutation<Variables, Result>(
  source: LogicSource,
  send: (variables: Variables) => Promise<Result>,
  options: {
    optimistic: (game: LogicBoardGame, variables: Variables) => LogicBoardGame
    boardOf: (result: Result) => LogicBoardGame
    onSuccess?: (result: Result, variables: Variables) => void
    onError?: (error: unknown) => void
  },
) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationKey: boardKey(source),
    scope: { id: `logic-board-${source.name}` },
    mutationFn: send,
    onMutate: async (variables: Variables) => {
      // A refetch that started earlier could finish later and bring back an older board.
      await queryClient.cancelQueries({ queryKey: gameKey(source) })
      const game = queryClient.getQueryData<LogicBoardGame>(gameKey(source))
      if (game) queryClient.setQueryData(gameKey(source), options.optimistic(game, variables))
    },
    onSuccess: (result, variables) => {
      // This change is still counted as running, so 1 means no newer one is waiting.
      if (queryClient.isMutating({ mutationKey: boardKey(source) }) <= 1) {
        queryClient.setQueryData(gameKey(source), options.boardOf(result))
      }
      options.onSuccess?.(result, variables)
    },
    onError: (error) => {
      // The screen may show a change the server never made: load the real board again.
      queryClient.invalidateQueries({ queryKey: gameKey(source) })
      options.onError?.(error)
    },
  })
}

/** Set a cell to empty, an X or a sun. */
export function useCellMutation(source: LogicSource, callbacks: BoardCallbacks = {}) {
  return useBoardMutation(source, (change: CellChange) => source.setCell(change), {
    optimistic: withChange,
    boardOf: (result) => result.game,
    onSuccess: (result, change) => {
      if (result.rejected) callbacks.onRejected?.(change.cell, result.conflicts)
    },
    onError: callbacks.onError,
  })
}

/** Remove every sun and X. Mistakes, hints and time are kept. */
export function useClearMutation(source: LogicSource, callbacks: BoardCallbacks = {}) {
  return useBoardMutation(source, () => source.clear(), {
    optimistic: (game) => ({ ...game, suns: [], marks: [] }),
    boardOf: (game) => game,
    onError: callbacks.onError,
  })
}

/**
 * Take a hint: the server picks the cell, so nothing changes until it answers. It goes in the
 * same queue as the cell changes, so it never overtakes a sun the player just placed.
 */
export function useHintMutation(source: LogicSource, callbacks: BoardCallbacks = {}) {
  return useBoardMutation(source, () => source.hint(), {
    optimistic: (game) => game,
    boardOf: (game) => game,
    onError: callbacks.onError,
  })
}

/**
 * Give up. Like a hint, it waits in the same queue as the cell changes, so a sun the player
 * just placed is saved first.
 */
export function useGiveUpMutation(source: LogicSource, callbacks: BoardCallbacks = {}) {
  return useBoardMutation(source, () => source.giveUp(), {
    optimistic: (game) => game,
    boardOf: (game) => game,
    onError: callbacks.onError,
  })
}

/**
 * Start a practice on a new grid of `size` (the last practice's size when undefined). It waits
 * in the same queue as the cell changes, so none of them lands on the new grid.
 */
export function useNewPracticeMutation(callbacks: BoardCallbacks = {}) {
  return useBoardMutation(practiceSource, (size: PracticeSize | undefined) => startPractice(size), {
    optimistic: (game) => game,
    boardOf: (game) => game,
    onError: callbacks.onError,
  })
}

export function useLogicHeartbeat(source: LogicSource, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(source.heartbeat, active)
}

/** The badges this finished game earned, for the end-of-game screen. */
export function useEarnedBadges(day: GameDay, enabled: MaybeRefOrGetter<boolean> = true) {
  return useEarnedBadgesQuery('logic', day, enabled)
}

/** This game's streak, for its end-of-game screen (null for a guest). */
export function useGameStreak(enabled: MaybeRefOrGetter<boolean> = true) {
  return useGameStreakQuery('logic', enabled)
}
