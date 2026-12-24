// Types of the Archive feature.

export type GameKey = 'word' | 'logic' | 'math' | 'trivia' | 'geo' | 'between'

export type ArchiveStatus = 'not_played' | 'in_progress' | 'completed'

/** A past puzzle and what the player did with it. `date` is `YYYY-MM-DD`. */
export interface ArchiveEntry {
  game: GameKey
  date: string
  status: ArchiveStatus
}
