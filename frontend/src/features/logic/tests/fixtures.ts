import type { LogicGame } from '../types'

/** A 2 × 2 game in progress; tests override what they need. */
export function makeGame(overrides: Partial<LogicGame> = {}): LogicGame {
  return {
    date: '2026-11-05',
    status: 'in_progress',
    given_up: false,
    size: 2,
    regions: [
      [0, 1],
      [0, 1],
    ],
    suns: [],
    marks: [],
    mistakes: 0,
    hints: [],
    hint_penalty: 100,
    solved: null,
    score: null,
    duration_ms: null,
    solution: null,
    elapsed_ms: 0,
    ...overrides,
  }
}
