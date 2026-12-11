// Thin wrappers over the generated API client for the Social (friends) feature.
import { http } from '@/api/http'

import type {
  FriendListResponse,
  FriendRequestItem,
  FriendRequestsResponse,
  UserSearchResponse,
} from '../types'

export function fetchFriends() {
  return http.get<FriendListResponse>('/social/friends/')
}

export function fetchFriendRequests() {
  return http.get<FriendRequestsResponse>('/social/requests/')
}

export function sendFriendRequest(toUserId: number) {
  return http.post<FriendRequestItem>('/social/requests/', { to_user_id: toUserId })
}

export function acceptFriendRequest(requestId: number) {
  return http.post<FriendRequestItem>(`/social/requests/${requestId}/accept/`)
}

export function declineFriendRequest(requestId: number) {
  return http.post<FriendRequestItem>(`/social/requests/${requestId}/decline/`)
}

export function searchUsers(query: string) {
  return http.get<UserSearchResponse>(`/social/users/search/?q=${encodeURIComponent(query)}`)
}
