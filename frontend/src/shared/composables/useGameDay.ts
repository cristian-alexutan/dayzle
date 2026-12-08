import { inject } from 'vue'
import { routeLocationKey } from 'vue-router'

/**
 * The day a game is played: `today`, or the date in the route (`/games/word/archive/2026-11-07`)
 * when the player opens a past puzzle from the archive. Read it once when the game opens. Without
 * a router (a game mounted on its own) it is `today`.
 */
export function useGameDay(): string {
  const day = inject(routeLocationKey, null)?.params.day
  return typeof day === 'string' ? day : 'today'
}
