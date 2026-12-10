// Thin wrappers over the HTTP client for the Leaderboards feature.
import { http } from '@/api/http'

import type { GameKey, Leaderboard } from '../types'

/** Today's leaderboard for a game: the top `limit` players and the viewer's own row. */
export function fetchLeaderboard(game: GameKey, limit?: number) {
  const query = limit === undefined ? '' : `?limit=${limit}`
  return http.get<Leaderboard>(`/leaderboards/${game}/today/${query}`)
}
