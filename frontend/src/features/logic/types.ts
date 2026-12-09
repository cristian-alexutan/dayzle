// Types of the Logic feature.
import type { components } from '@/api/generated/schema'

/** A cell of the grid as [row, col], counted from 0. */
export type Cell = [number, number]

/** What a cell shows: nothing, the player's X note, or a sun. */
export type CellContent = components['schemas']['ContentEnum']

/** A grid size a practice can have. */
export type PracticeSize = components['schemas']['SizeEnum']

/** Every practice size, in order. Typed against the API, so the list must match the backend's. */
export const PRACTICE_SIZES = Object.keys({ 5: 0, 6: 0, 7: 0, 8: 0 } satisfies Record<
  PracticeSize,
  0
>).map(Number) as PracticeSize[]

/** A change the player makes to one cell. */
export interface CellChange {
  cell: Cell
  content: CellContent
}

/** A board from the API, with its cells typed as `Cell`. */
type WithCells<Board> = Omit<Board, 'suns' | 'marks' | 'hints' | 'solution'> & {
  suns: Cell[]
  marks: Cell[]
  hints: Cell[]
  /** The sun of every row, sent only once the game is finished. */
  solution: Cell[] | null
}

/**
 * The player's game. `solved`, `score` and `duration_ms` are null until it ends. `hints` are the
 * cells where hints showed a sun goes; each costs `hint_penalty` points at the end.
 */
export type LogicGame = WithCells<components['schemas']['LogicGame']>

/** A subscriber's practice game: a generated grid with no date, timed like the daily. */
export type LogicPractice = WithCells<components['schemas']['LogicPractice']>

/** A game the view can show: the daily one or a practice. */
export type LogicBoardGame = LogicGame | LogicPractice

/** The server's answer to a cell change: whether a new sun was rejected, and the new board. */
export type CellResult = Omit<components['schemas']['CellResult'], 'conflicts' | 'game'> & {
  conflicts: Cell[]
  game: LogicBoardGame
}

/** The day in the URL: `today` or a date such as `2026-11-05`. */
export type GameDay = string
