// Types for the Social (friends) feature, derived from the generated OpenAPI schema.
import type { components } from '@/api/generated/schema'

export type SocialUser = components['schemas']['SocialUser']

export type FriendRequestStatus = components['schemas']['FriendshipStatusEnum']

export type RelationshipStatus = components['schemas']['RelationshipEnum']

export type FriendRequestItem = components['schemas']['FriendRequest']

export type FriendListResponse = components['schemas']['FriendListResponse']

export type FriendRequestsResponse = components['schemas']['FriendRequestsResponse']

export type UserSearchResult = components['schemas']['UserSearchResult']

export type UserSearchResponse = components['schemas']['UserSearchResponse']
