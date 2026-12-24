// Types of the Between feature.
import type { components } from '@/api/generated/schema'

/** One guess: its place compared with the secret, and how many dictionary words away it is. */
export type Guess = components['schemas']['BetweenGuess']

/** The player's daily game. `answer`, `solved`, `score` and `duration_ms` are null until it ends. */
export type BetweenGame = components['schemas']['BetweenGame']

/** A subscriber's practice game: a random secret, apart from the daily one. */
export type BetweenPractice = components['schemas']['BetweenPractice']

/** A board the view can show: the daily game or a practice. */
export type BetweenBoardGame = BetweenGame | BetweenPractice

/** The day in the URL: `today` or a date such as `2026-10-27`. */
export type GameDay = string
