// Public entry of the Social (friends) feature: the only file other code may import from.
export {
  isAuthRequiredError,
  socialErrorCode,
  socialErrorKey,
  socialKeys,
  useAcceptFriendRequestMutation,
  useDeclineFriendRequestMutation,
  useFriendRequestsQuery,
  useFriendsQuery,
  useSendFriendRequestMutation,
  useUserSearchQuery,
} from './api/queries'
export { default as FriendRequestsPanel } from './components/FriendRequestsPanel.vue'
export { default as FriendSearch } from './components/FriendSearch.vue'
export { default as FriendsList } from './components/FriendsList.vue'
export { socialRoutes } from './routes'
export type {
  FriendListResponse,
  FriendRequestItem,
  FriendRequestsResponse,
  FriendRequestStatus,
  RelationshipStatus,
  SocialUser,
  UserSearchResponse,
  UserSearchResult,
} from './types'
