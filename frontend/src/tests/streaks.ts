// Streak responses for tests of the screens that show streaks.
import type { Streaks } from '@/api/stats'

const zero = { current: 0, best: 0 }

/** The streaks of a signed-in player; `overrides` replace whole parts. */
export function makeStreaks(overrides: Partial<Streaks> = {}): Streaks {
  return {
    platform: { current: 4, best: 9 },
    games: { word: { current: 3, best: 5 }, logic: zero, math: zero, trivia: zero, geo: zero },
    ...overrides,
  }
}

export function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

/** What the backend answers a guest who asks for streaks. */
export function guestResponse() {
  return jsonResponse(403, {
    error: { code: 'not_authenticated', message: 'Not signed in.', details: null },
  })
}
