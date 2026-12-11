// Thin wrappers over the HTTP client for the Math feature.
import { http } from '@/api/http'

import type { GameDay, MathGame, MathPractice, StepInput } from '../types'

/** Only what the player chose is sent: the server replays the steps and computes every result. */
function toInput(steps: StepInput[]): StepInput[] {
  return steps.map(({ left, op, right }) => ({ left, op, right }))
}

export function fetchGame(day: GameDay) {
  return http.get<MathGame>(`/games/math/${day}/`)
}

export function saveProgress(day: GameDay, steps: StepInput[]) {
  return http.post<MathGame>(`/games/math/${day}/progress/`, { steps: toInput(steps) })
}

export function submitGame(day: GameDay, steps: StepInput[]) {
  return http.post<MathGame>(`/games/math/${day}/submit/`, { steps: toInput(steps) })
}

/** Reveal the next step of the solution; it comes back in the board's `hint_steps`. */
export function requestHint(day: GameDay) {
  return http.post<MathGame>(`/games/math/${day}/hint/`)
}

/** End the game unsolved; the response is the finished game, with the example solution. */
export function sendGiveUp(day: GameDay) {
  return http.post<MathGame>(`/games/math/${day}/give-up/`)
}

export function fetchPractice() {
  return http.get<MathPractice>('/games/math/practice/')
}

export function startPractice() {
  return http.post<MathPractice>('/games/math/practice/new/')
}

export function savePracticeProgress(steps: StepInput[]) {
  return http.post<MathPractice>('/games/math/practice/progress/', { steps: toInput(steps) })
}

export function submitPractice(steps: StepInput[]) {
  return http.post<MathPractice>('/games/math/practice/submit/', { steps: toInput(steps) })
}

/** Reveal the next step of the practice puzzle's solution, in the board's `hint_steps`. */
export function requestPracticeHint() {
  return http.post<MathPractice>('/games/math/practice/hint/')
}

export function sendPracticeGiveUp() {
  return http.post<MathPractice>('/games/math/practice/give-up/')
}

/** Keeps the server's clock running while the game is visible; see useHeartbeat. */
export function sendHeartbeat(day: GameDay) {
  return http.post<void>(`/results/math/${day}/heartbeat/`)
}
