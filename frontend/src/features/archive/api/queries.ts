// TanStack Query hooks for the Archive feature.
import { useQuery } from '@tanstack/vue-query'
import { toValue, type MaybeRefOrGetter } from 'vue'

import { ApiError } from '@/api/http'

import type { GameKey } from '../types'
import { fetchArchive } from './endpoints'

export function useArchiveQuery(game: MaybeRefOrGetter<GameKey | undefined>) {
  return useQuery({
    queryKey: ['archive', 'list', () => toValue(game) ?? 'all'],
    queryFn: () => fetchArchive(toValue(game)),
    retry: false,
  })
}

/** The HTTP status of a failed archive request: 401 for a guest, 403 without a subscription. */
export function archiveErrorStatus(error: unknown): number | null {
  return error instanceof ApiError ? error.status : null
}
