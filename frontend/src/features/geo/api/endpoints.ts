// Thin wrappers over the HTTP client for the GeoGuesser feature.
import { http } from '@/api/http'

import type { GameDay, GeoGame, GeoPractice, GuessInput, Region, RegionKey } from '../types'

/** `?region=<key>` when a region is chosen; the backend plays the default region otherwise. */
function regionQuery(region: RegionKey) {
  return region ? `?region=${encodeURIComponent(region)}` : ''
}

export function fetchRegions() {
  return http.get<Region[]>('/games/geo/regions/')
}

/** Opening the game starts it, and its clock, on the first visit of the day. */
export function fetchGame(day: GameDay, region?: RegionKey) {
  return http.get<GeoGame>(`/games/geo/${day}/${regionQuery(region)}`)
}

export function sendGuess(day: GameDay, { round, lat, lng }: GuessInput, region?: RegionKey) {
  return http.post<GeoGame>(`/games/geo/${day}/guess/${regionQuery(region)}`, { round, lat, lng })
}

/** A circle around the current round's spot (409 `nothing_to_hint` after the first one). */
export function sendHint(day: GameDay, region?: RegionKey) {
  return http.post<GeoGame>(`/games/geo/${day}/hint/${regionQuery(region)}`)
}

/** End the game unsolved; the response is the finished game, with every round's spot. */
export function sendGiveUp(day: GameDay, region?: RegionKey) {
  return http.post<GeoGame>(`/games/geo/${day}/give-up/${regionQuery(region)}`)
}

export function fetchPractice() {
  return http.get<GeoPractice>('/games/geo/practice/')
}

/** A new practice game in `region`, or in the region of the last one when undefined. */
export function startPractice(region?: RegionKey) {
  return http.post<GeoPractice>('/games/geo/practice/new/', region ? { region } : {})
}

export function sendPracticeGuess({ round, lat, lng }: GuessInput) {
  return http.post<GeoPractice>('/games/geo/practice/guess/', { round, lat, lng })
}

export function sendPracticeHint() {
  return http.post<GeoPractice>('/games/geo/practice/hint/')
}

export function sendPracticeGiveUp() {
  return http.post<GeoPractice>('/games/geo/practice/give-up/')
}

/** Keeps the server's clock running while the game is visible; see useHeartbeat. */
export function sendHeartbeat(day: GameDay) {
  return http.post<void>(`/results/geo/${day}/heartbeat/`)
}
