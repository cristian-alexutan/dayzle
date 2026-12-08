// TanStack Query hooks for the Social (friends) feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { ApiError } from '@/api/http'

import type { FriendRequestItem } from '../types'
import {
  acceptFriendRequest,
  declineFriendRequest,
  fetchFriendRequests,
  fetchFriends,
  searchUsers,
  sendFriendRequest,
} from './endpoints'

export const socialKeys = {
  all: ['social'] as const,
  friends: ['social', 'friends'] as const,
  requests: ['social', 'requests'] as const,
  search: (query: string) => ['social', 'search', query] as const,
}

const ERROR_KEYS: Record<string, string> = {
  self_friend_request: 'social.errors.selfRequest',
  already_friends: 'social.errors.alreadyFriends',
  friend_request_exists: 'social.errors.requestExists',
  user_not_found: 'social.errors.userNotFound',
  friend_request_not_pending: 'social.errors.notPending',
  not_request_recipient: 'social.errors.notRecipient',
}

/** The backend's error code (`friend_request_exists`, ...), or null for any other error. */
export function socialErrorCode(error: unknown): string | null {
  return error instanceof ApiError ? error.code : null
}

/** Translate a backend error into a localized user-facing message key. */
export function socialErrorKey(error: unknown): string {
  const code = socialErrorCode(error)
  return (code && ERROR_KEYS[code]) || 'social.errors.generic'
}

/** True when the backend rejected an anonymous session (`401` or `403`). */
export function isAuthRequiredError(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 401 || error.status === 403)
}

export function useFriendsQuery() {
  return useQuery({
    queryKey: socialKeys.friends,
    queryFn: fetchFriends,
  })
}

export function useFriendRequestsQuery() {
  return useQuery({
    queryKey: socialKeys.requests,
    queryFn: fetchFriendRequests,
  })
}

export function useUserSearchQuery(query: Ref<string>) {
  const trimmed = computed(() => query.value.trim())
  return useQuery({
    queryKey: computed(() => socialKeys.search(trimmed.value)),
    queryFn: () => searchUsers(trimmed.value),
    enabled: computed(() => trimmed.value.length > 0),
  })
}

function useSocialMutation<Arg>(mutationFn: (arg: Arg) => Promise<FriendRequestItem>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: socialKeys.all })
    },
  })
}

export function useSendFriendRequestMutation() {
  return useSocialMutation(sendFriendRequest)
}

export function useAcceptFriendRequestMutation() {
  return useSocialMutation(acceptFriendRequest)
}

export function useDeclineFriendRequestMutation() {
  return useSocialMutation(declineFriendRequest)
}
