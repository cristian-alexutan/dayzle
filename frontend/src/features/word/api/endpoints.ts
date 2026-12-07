// Thin wrappers over the HTTP client for the Word feature.
import { http } from '@/api/http'

import type { GameDay, WordGame, WordPractice } from '../types'

export function fetchGame(day: GameDay) {
  return http.get<WordGame>(`/games/word/${day}/`)
}

export function sendGuess(day: GameDay, guess: string) {
  return http.post<WordGame>(`/games/word/${day}/guess/`, { guess })
}

/** Reveal a letter of the word not discovered yet (409 `nothing_to_hint` when none is left). */
export function sendHint(day: GameDay) {
  return http.post<WordGame>(`/games/word/${day}/hint/`)
}

/** End the game unsolved; the response is the finished game, with the word. */
export function sendGiveUp(day: GameDay) {
  return http.post<WordGame>(`/games/word/${day}/give-up/`)
}

export function sendHeartbeat(day: GameDay) {
  return http.post<void>(`/results/word/${day}/heartbeat/`)
}

export function fetchPractice() {
  return http.get<WordPractice>('/games/word/practice/')
}

export function startPractice() {
  return http.post<WordPractice>('/games/word/practice/new/')
}

export function sendPracticeGuess(guess: string) {
  return http.post<WordPractice>('/games/word/practice/guess/', { guess })
}

export function sendPracticeHint() {
  return http.post<WordPractice>('/games/word/practice/hint/')
}

export function sendPracticeGiveUp() {
  return http.post<WordPractice>('/games/word/practice/give-up/')
}
