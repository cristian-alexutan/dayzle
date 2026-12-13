import { useQueryClient, type QueryClient } from '@tanstack/vue-query'
import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { ApiError } from '@/api/http'
import { mountWithPlugins } from '@/tests/utils'

import {
  isAuthRequiredError,
  socialErrorKey,
  socialKeys,
  useAcceptFriendRequestMutation,
  useDeclineFriendRequestMutation,
  useFriendRequestsQuery,
  useFriendsQuery,
  useSendFriendRequestMutation,
  useUserSearchQuery,
} from '../api/queries'
import type { FriendRequestItem, FriendRequestsResponse, UserSearchResponse } from '../types'

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

const REQUEST_ITEM: FriendRequestItem = {
  id: 10,
  from_user: { id: 1, username: 'andrei', display_name: 'Andrei Maxim' },
  to_user: { id: 2, username: 'maria', display_name: 'Maria Popescu' },
  status: 'pending',
  created_at: '2026-12-08T10:00:00Z',
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('social queries and mutations', () => {
  it('fetches friends, requests, and user search only when query is non-blank', async () => {
    const searchPayload: UserSearchResponse = {
      results: [
        {
          id: 2,
          username: 'maria',
          display_name: 'Maria Popescu',
          relationship: 'none',
          friendship_id: null,
        },
      ],
    }
    const requestsPayload: FriendRequestsResponse = { received: [], sent: [REQUEST_ITEM] }
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse(200, { friends: [] }))
      .mockResolvedValueOnce(jsonResponse(200, requestsPayload))
      .mockResolvedValueOnce(jsonResponse(200, searchPayload))
    vi.stubGlobal('fetch', fetchMock)

    const term = ref('   ')
    let friends: ReturnType<typeof useFriendsQuery> | undefined
    let requests: ReturnType<typeof useFriendRequestsQuery> | undefined
    let search: ReturnType<typeof useUserSearchQuery> | undefined

    const Harness = defineComponent({
      setup() {
        friends = useFriendsQuery()
        requests = useFriendRequestsQuery()
        search = useUserSearchQuery(term)
        return () => null
      },
    })

    const wrapper = mountWithPlugins(Harness)
    await flushPromises()

    expect(friends?.data.value).toEqual({ friends: [] })
    expect(requests?.data.value).toEqual(requestsPayload)
    // Search stays disabled while the trimmed term is empty.
    expect(fetchMock).toHaveBeenCalledTimes(2)

    term.value = 'Maria'
    await flushPromises()
    expect(fetchMock).toHaveBeenCalledTimes(3)
    expect(search?.data.value).toEqual(searchPayload)
    wrapper.unmount()
  })

  it('invalidates social queries after send, accept, and decline mutations', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse(200, { ...REQUEST_ITEM, status: 'accepted' }))
    vi.stubGlobal('fetch', fetchMock)

    let queryClient: QueryClient | undefined
    let send: ReturnType<typeof useSendFriendRequestMutation> | undefined
    let accept: ReturnType<typeof useAcceptFriendRequestMutation> | undefined
    let decline: ReturnType<typeof useDeclineFriendRequestMutation> | undefined

    const Harness = defineComponent({
      setup() {
        queryClient = useQueryClient()
        send = useSendFriendRequestMutation()
        accept = useAcceptFriendRequestMutation()
        decline = useDeclineFriendRequestMutation()
        return () => null
      },
    })

    const wrapper = mountWithPlugins(Harness)
    const invalidateSpy = vi.spyOn(queryClient!, 'invalidateQueries')

    send!.mutate(2)
    await flushPromises()
    accept!.mutate(10)
    await flushPromises()
    decline!.mutate(10)
    await flushPromises()

    expect(invalidateSpy).toHaveBeenCalledTimes(3)
    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: socialKeys.all })
    wrapper.unmount()
  })

  it('maps error codes and auth-required HTTP statuses', () => {
    expect(socialErrorKey(new ApiError(409, 'already_friends', 'Already friends'))).toBe(
      'social.errors.alreadyFriends',
    )
    expect(socialErrorKey(new ApiError(400, 'self_friend_request', 'Self'))).toBe(
      'social.errors.selfRequest',
    )
    expect(socialErrorKey(new Error('unknown'))).toBe('social.errors.generic')
    expect(isAuthRequiredError(new ApiError(403, 'not_authenticated', 'Auth required'))).toBe(true)
    expect(isAuthRequiredError(new ApiError(500, 'http_error', 'Server error'))).toBe(false)
  })
})
