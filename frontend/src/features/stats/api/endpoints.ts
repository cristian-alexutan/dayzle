// Thin wrappers over the HTTP client for the Stats feature.
import { http } from '@/api/http'

import type { BadgeStatus } from '../types'

export function fetchBadges() {
  return http.get<BadgeStatus[]>('/stats/badges/')
}
