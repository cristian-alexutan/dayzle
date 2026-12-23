import type { FoundGroup, GroupsGame } from '../types'

export const groups: FoundGroup[] = [
  { level: 1, title: 'Râuri', words: ['OLT', 'MUREȘ', 'SIRET', 'PRUT'] },
  { level: 2, title: 'Instrumente', words: ['NAI', 'CIMPOI', 'ȚAMBAL', 'CAVAL'] },
  { level: 3, title: 'Mâncăruri', words: ['SARMALE', 'MICI', 'COZONAC', 'MĂMĂLIGĂ'] },
  { level: 4, title: '___ de mare', words: ['CAL', 'STEA', 'ARICI', 'LUP'] },
]

export const words = groups.flatMap((group) => group.words)

export function makeGame(overrides: Partial<GroupsGame> = {}): GroupsGame {
  return {
    date: '2026-12-24',
    status: 'in_progress',
    given_up: false,
    words,
    found: [],
    guesses: [],
    mistakes: 0,
    max_mistakes: 4,
    score: null,
    max_score: 100,
    solved: null,
    duration_ms: null,
    solution: null,
    ...overrides,
  }
}

export function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

export function errorResponse(status: number, code: string) {
  return jsonResponse(status, { error: { code, message: code, details: null } })
}
