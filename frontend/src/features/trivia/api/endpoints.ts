// Thin wrappers over the HTTP client for the Trivia feature.
import { http } from '@/api/http'

import type { GameDay, TriviaGame, TriviaPractice } from '../types'

export function fetchGame(day: GameDay) {
  return http.get<TriviaGame>(`/games/trivia/${day}/`)
}

export function sendAnswer(day: GameDay, question: number, choice: number) {
  return http.post<TriviaGame>(`/games/trivia/${day}/answer/`, { question, choice })
}

/** 50/50 on the current question (409 `nothing_to_hint` if it already had its hint). */
export function sendHint(day: GameDay) {
  return http.post<TriviaGame>(`/games/trivia/${day}/hint/`)
}

/** End the quiz unsolved; the response is the finished quiz, with every correct choice. */
export function sendGiveUp(day: GameDay) {
  return http.post<TriviaGame>(`/games/trivia/${day}/give-up/`)
}

export function fetchPractice() {
  return http.get<TriviaPractice>('/games/trivia/practice/')
}

export function startPractice() {
  return http.post<TriviaPractice>('/games/trivia/practice/new/')
}

export function sendPracticeAnswer(question: number, choice: number) {
  return http.post<TriviaPractice>('/games/trivia/practice/answer/', { question, choice })
}

export function sendPracticeHint() {
  return http.post<TriviaPractice>('/games/trivia/practice/hint/')
}

export function sendPracticeGiveUp() {
  return http.post<TriviaPractice>('/games/trivia/practice/give-up/')
}

export function sendHeartbeat(day: GameDay) {
  return http.post<void>(`/results/trivia/${day}/heartbeat/`)
}
