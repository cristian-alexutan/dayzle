import { http } from '@/api/http'

import type { GameDay, GroupsGame } from '../types'

export function fetchGame(day: GameDay) {
  return http.get<GroupsGame>(`/games/groups/${day}/`)
}

export function sendGuess(day: GameDay, words: string[]) {
  return http.post<GroupsGame>(`/games/groups/${day}/guess/`, { words })
}

export function sendGiveUp(day: GameDay) {
  return http.post<GroupsGame>(`/games/groups/${day}/give-up/`)
}

export function sendHeartbeat(day: GameDay) {
  return http.post<void>(`/results/groups/${day}/heartbeat/`)
}
