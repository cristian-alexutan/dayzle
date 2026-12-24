// Thin wrappers over the HTTP client for the Between feature.
import { http } from '@/api/http'

import type { GameDay, BetweenGame, BetweenPractice } from '../types'

export function fetchGame(day: GameDay) {
  return http.get<BetweenGame>(`/games/between/${day}/`)
}

export function sendGuess(day: GameDay, guess: string) {
  return http.post<BetweenGame>(`/games/between/${day}/guess/`, { guess })
}

/** Reveal the next letter of the secret (409 `nothing_to_hint` when all are known). */
export function sendHint(day: GameDay) {
  return http.post<BetweenGame>(`/games/between/${day}/hint/`)
}

/** End the game unsolved; the response is the finished game, with the secret. */
export function sendGiveUp(day: GameDay) {
  return http.post<BetweenGame>(`/games/between/${day}/give-up/`)
}

export function sendHeartbeat(day: GameDay) {
  return http.post<void>(`/results/between/${day}/heartbeat/`)
}

export function fetchPractice() {
  return http.get<BetweenPractice>('/games/between/practice/')
}

export function startPractice() {
  return http.post<BetweenPractice>('/games/between/practice/new/')
}

export function sendPracticeGuess(guess: string) {
  return http.post<BetweenPractice>('/games/between/practice/guess/', { guess })
}

export function sendPracticeHint() {
  return http.post<BetweenPractice>('/games/between/practice/hint/')
}

export function sendPracticeGiveUp() {
  return http.post<BetweenPractice>('/games/between/practice/give-up/')
}
