import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import type { MaybeRefOrGetter } from 'vue'

import { useEarnedBadgesQuery } from '@/api/earnedBadges'
import { useGameStreakQuery } from '@/api/stats'
import { useHeartbeat } from '@/shared/composables/useHeartbeat'

import type { GameDay, GroupsGame } from '../types'
import { fetchGame, sendGiveUp, sendGuess, sendHeartbeat } from './endpoints'

const gameKey = (day: GameDay) => ['groups', 'game', day]

export { errorCode } from '@/api/http'

export function useGroupsGameQuery(day: GameDay) {
  return useQuery({ queryKey: gameKey(day), queryFn: () => fetchGame(day) })
}

function useBoardMutation<Input>(day: GameDay, send: (input: Input) => Promise<GroupsGame>) {
  const queryClient = useQueryClient()
  const queryKey = gameKey(day)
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

export function useGuessMutation(day: GameDay) {
  return useBoardMutation(day, (words: string[]) => sendGuess(day, words))
}

export function useGiveUpMutation(day: GameDay) {
  return useBoardMutation(day, () => sendGiveUp(day))
}

export function useGroupsHeartbeat(day: GameDay, active: MaybeRefOrGetter<boolean>) {
  useHeartbeat(() => sendHeartbeat(day), active)
}

export function useEarnedBadges(day: GameDay) {
  return useEarnedBadgesQuery('groups', day, true)
}

export function useGameStreak() {
  return useGameStreakQuery('groups')
}
