// Thin wrappers over the HTTP client for the Logic feature.
import { http } from '@/api/http'

import type {
  CellChange,
  CellResult,
  GameDay,
  LogicGame,
  LogicPractice,
  PracticeSize,
} from '../types'

export function fetchGame(day: GameDay) {
  return http.get<LogicGame>(`/games/logic/${day}/`)
}

export function setCell(day: GameDay, { cell: [row, col], content }: CellChange) {
  return http.post<CellResult>(`/games/logic/${day}/cell/`, { row, col, content })
}

export function clearBoard(day: GameDay) {
  return http.post<LogicGame>(`/games/logic/${day}/clear/`)
}

/** Show where a sun goes (409 `nothing_to_hint` when every row has its sun or a hint). */
export function sendHint(day: GameDay) {
  return http.post<LogicGame>(`/games/logic/${day}/hint/`)
}

/** End the game unsolved; the response is the finished game, with the solution. */
export function sendGiveUp(day: GameDay) {
  return http.post<LogicGame>(`/games/logic/${day}/give-up/`)
}

export function sendHeartbeat(day: GameDay) {
  return http.post<void>(`/results/logic/${day}/heartbeat/`)
}

export function fetchPractice() {
  return http.get<LogicPractice>('/games/logic/practice/')
}

/** A new practice grid of `size`, or of the last practice's size when undefined. */
export function startPractice(size?: PracticeSize) {
  return http.post<LogicPractice>('/games/logic/practice/new/', size ? { size } : {})
}

export function setPracticeCell({ cell: [row, col], content }: CellChange) {
  return http.post<CellResult>('/games/logic/practice/cell/', { row, col, content })
}

export function clearPractice() {
  return http.post<LogicPractice>('/games/logic/practice/clear/')
}

export function sendPracticeHint() {
  return http.post<LogicPractice>('/games/logic/practice/hint/')
}

export function sendPracticeGiveUp() {
  return http.post<LogicPractice>('/games/logic/practice/give-up/')
}

export function sendPracticeHeartbeat() {
  return http.post<void>('/results/logic/practice/heartbeat/')
}
