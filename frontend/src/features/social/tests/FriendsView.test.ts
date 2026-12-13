import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import type { FriendRequestsResponse, UserSearchResponse } from '../types'
import FriendsView from '../views/FriendsView.vue'

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

afterEach(() => {
  vi.restoreAllMocks()
})

async function mountFriendsView() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/friends', component: FriendsView },
      { path: '/login', component: { template: '<div />' } },
    ],
  })
  await router.push('/friends')
  await router.isReady()

  const wrapper = mountWithPlugins(FriendsView, {
    global: { plugins: [router] },
  })
  await flushPromises()
  return { wrapper, router }
}

describe('FriendsView', () => {
  it('prompts anonymous guests to sign in', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          jsonResponse(403, {
            error: { code: 'not_authenticated', message: 'Authentication required', details: null },
          }),
        ),
      ),
    )

    const { wrapper } = await mountFriendsView()

    expect(wrapper.find('[data-test="friends-locked"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="locked-message"]').text()).toBe(
      'Autentifică-te pentru a căuta utilizatori și a gestiona lista ta de prieteni.',
    )
    expect(wrapper.find('[data-test="locked-button"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('searches users with status badges, sends friend request, and accepts/declines requests', async () => {
    const alice = { id: 1, username: 'alice', display_name: 'Alice P' }
    const maria = { id: 2, username: 'maria', display_name: 'Maria C' }
    const david = { id: 3, username: 'david', display_name: 'David B' }
    const stefan = { id: 4, username: 'stefan', display_name: 'Stefan S' }
    const sofia = { id: 5, username: 'sofia', display_name: 'Sofia B' }

    const friendsList = [maria]
    const requestsState: {
      -readonly [K in keyof FriendRequestsResponse]: FriendRequestsResponse[K]
    } = {
      received: [
        {
          id: 21,
          from_user: david,
          to_user: alice,
          status: 'pending',
          created_at: '2026-12-08T09:00:00Z',
        },
        {
          id: 22,
          from_user: stefan,
          to_user: alice,
          status: 'pending',
          created_at: '2026-12-08T09:05:00Z',
        },
      ],
      sent: [
        {
          id: 23,
          from_user: alice,
          to_user: sofia,
          status: 'pending',
          created_at: '2026-12-08T09:10:00Z',
        },
      ],
    }

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === 'string' ? input : input.toString()
      const method = init?.method ?? 'GET'

      if (url.endsWith('/social/friends/') && method === 'GET') {
        return jsonResponse(200, { friends: friendsList })
      }
      if (url.endsWith('/social/requests/') && method === 'GET') {
        return jsonResponse(200, requestsState)
      }
      if (url.includes('/social/users/search/') && method === 'GET') {
        const searchData: UserSearchResponse = {
          results: [
            { ...maria, relationship: 'friend', friendship_id: 20 },
            { ...sofia, relationship: 'request_sent', friendship_id: 23 },
            { ...david, relationship: 'request_received', friendship_id: 21 },
            {
              id: 6,
              username: 'razvan',
              display_name: 'Razvan B',
              relationship: 'none',
              friendship_id: null,
            },
          ],
        }
        return jsonResponse(200, searchData)
      }
      if (url.endsWith('/social/requests/') && method === 'POST') {
        const razvan = { id: 6, username: 'razvan', display_name: 'Razvan B' }
        const created = {
          id: 24,
          from_user: alice,
          to_user: razvan,
          status: 'pending' as const,
          created_at: '2026-12-08T09:20:00Z',
        }
        requestsState.sent = [created, ...requestsState.sent]
        return jsonResponse(201, created)
      }
      if (url.endsWith('/social/requests/21/accept/') && method === 'POST') {
        requestsState.received = requestsState.received.filter((r) => r.id !== 21)
        friendsList.push(david)
        return jsonResponse(200, {
          id: 21,
          from_user: david,
          to_user: alice,
          status: 'accepted',
          created_at: '2026-12-08T09:00:00Z',
        })
      }
      if (url.endsWith('/social/requests/22/decline/') && method === 'POST') {
        requestsState.received = requestsState.received.filter((r) => r.id !== 22)
        return jsonResponse(200, {
          id: 22,
          from_user: stefan,
          to_user: alice,
          status: 'declined',
          created_at: '2026-12-08T09:05:00Z',
        })
      }
      return jsonResponse(404, {})
    })
    vi.stubGlobal('fetch', fetchMock)

    const { wrapper } = await mountFriendsView()

    expect(wrapper.find('[data-test="friends-page"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="received-request-21"]').text()).toContain('David B')
    expect(wrapper.find('[data-test="sent-request-23"]').text()).toContain('Sofia B')
    expect(wrapper.find('[data-test="friend-item-2"]').text()).toContain('Maria C')

    // Search and check every relationship state.
    await wrapper.find('[data-test="friends-search-input"]').setValue('a')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(wrapper.find('[data-test="status-friend-2"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="status-request-sent-5"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="search-accept-3"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="add-friend-6"]').exists()).toBe(true)

    // Send friend request from search.
    await wrapper.find('[data-test="add-friend-6"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="sent-request-24"]').text()).toContain('Razvan B')

    // Accept one incoming request and decline the other.
    await wrapper.find('[data-test="accept-request-21"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="received-request-21"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="friend-item-3"]').text()).toContain('David B')

    await wrapper.find('[data-test="decline-request-22"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="received-request-22"]').exists()).toBe(false)

    wrapper.unmount()
  })
})
