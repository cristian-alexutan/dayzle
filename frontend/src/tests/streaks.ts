// Streak and stats responses for tests of the screens that show them.
import type { GameStats, Streaks } from '@/api/stats'

const zero = { current: 0, best: 0 }

/** The streaks of a signed-in player; `overrides` replace whole parts. */
export function makeStreaks(overrides: Partial<Streaks> = {}): Streaks {
  return {
    platform: { current: 4, best: 9 },
    games: {
      word: { current: 3, best: 5 },
      logic: zero,
      math: zero,
      trivia: zero,
      geo: zero,
      between: zero,
    },
    ...overrides,
  }
}

/** The stats of a signed-in player who played some Word, Logic and Trivia, no Math or Geo. */
export function makeGameStats(overrides: Partial<GameStats> = {}): GameStats {
  return {
    word: { played: 4, win_rate: 75, avg_attempts: 3.7 },
    logic: { played: 2, avg_solve_ms: 95_000, best_solve_ms: 61_000 },
    math: { played: 0, avg_score: null, exact_solves: 0 },
    trivia: { played: 3, avg_score: 3.5, perfect_quizzes: 1 },
    geo: { played: 0, avg_score: null, best_score: null },
    between: { played: 0, win_rate: null, avg_attempts: null },
    ...overrides,
  }
}

/**
 * A fetch mock: each request to the streaks or stats endpoint gets a new response, and any
 * other request (the session, for example) the answer for a guest.
 */
export function statsFetch(responses: { streaks: () => Response; games: () => Response }) {
  return async (url: string) => {
    if (url.includes('/stats/games/')) return responses.games()
    if (url.includes('/stats/streaks/')) return responses.streaks()
    return jsonResponse(200, { is_authenticated: false, guest_id: 'g', user: null })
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
  return jsonResponse(401, {
    error: { code: 'authentication_required', message: 'Sign in to use this.', details: null },
  })
}
