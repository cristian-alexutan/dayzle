// Thin wrappers over the HTTP client for the Archive feature.
import { http } from '@/api/http'

import type { ArchiveEntry, GameKey } from '../types'

export function fetchArchive(game?: GameKey) {
  return http.get<ArchiveEntry[]>(
    game ? `/subscriptions/archive/?game=${game}` : '/subscriptions/archive/',
  )
}
