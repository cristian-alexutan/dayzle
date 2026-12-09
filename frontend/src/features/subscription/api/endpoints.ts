// Thin wrappers over the HTTP client for the Subscription feature.
import { http } from '@/api/http'

import type { SubscriptionStatus } from '../types'

export function fetchStatus() {
  return http.get<SubscriptionStatus>('/subscriptions/status/')
}

export function activate() {
  return http.post<SubscriptionStatus>('/subscriptions/activate/')
}

export function cancel() {
  return http.post<SubscriptionStatus>('/subscriptions/cancel/')
}
