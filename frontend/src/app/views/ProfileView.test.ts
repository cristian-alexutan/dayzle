import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { SessionState } from '@/features/auth'
import { makeGameStats, makeStreaks } from '@/tests/streaks'
import { mountWithPlugins } from '@/tests/utils'

import ProfileView from './ProfileView.vue'

const fetchMock = vi.fn()

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

const guest: SessionState = { is_authenticated: false, guest_id: 'g', user: null }
const signedIn: SessionState = {
  is_authenticated: true,
  guest_id: 'u',
  user: {
    id: 1,
    username: 'ana',
    email: 'ana@example.com',
    first_name: 'Ana',
    last_name: 'Pop',
    display_name: 'Ana Pop',
    is_subscriber: false,
    tier: 'user',
  },
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  localStorage.clear()
  fetchMock.mockReset()
  vi.unstubAllGlobals()
})

describe('ProfileView', () => {
  it('shows the name, the subscription, streaks, stats, badges and friends of a signed-in player', async () => {
    fetchMock.mockImplementation((url: string) =>
      Promise.resolve(
        url.includes('/accounts/me/')
          ? jsonResponse(200, signedIn)
          : url.includes('/subscriptions/status/')
            ? jsonResponse(200, { is_subscriber: false, tier: 'user', has_archive_access: false })
            : url.includes('/stats/streaks/')
              ? jsonResponse(200, makeStreaks())
              : url.includes('/stats/games/')
                ? jsonResponse(200, makeGameStats())
                : url.includes('/social/friends/')
                  ? jsonResponse(200, {
                      friends: [{ id: 2, username: 'ion', display_name: 'Ion Pop' }],
                    })
                  : jsonResponse(200, []),
      ),
    )
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/friends', component: { template: '<div />' } }],
    })
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="profile-name"]').text()).toBe('Ana Pop')
    expect(wrapper.find('[data-test="subscription-panel"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="badge-grid"]').exists()).toBe(true)

    const friends = wrapper.find('[data-test="friends-list-card"]')
    expect(friends.exists()).toBe(true)
    expect(friends.text()).toContain('Ion Pop')
    expect(friends.find('[data-test="manage-friends-link"]').attributes('href')).toBe('/friends')

    const streaks = wrapper.find('[data-test="profile-streaks"]')
    expect(streaks.find('[data-test="platform-streak"]').text()).toContain('4 zile')
    expect(streaks.find('[data-test="platform-streak"]').text()).toContain('Record: 9 zile')
    expect(streaks.find('[data-test="game-streak-word"]').text()).toContain('3 zile')
    expect(streaks.find('[data-test="game-streak-word"]').text()).toContain('5 zile')

    const stats = wrapper.find('[data-test="profile-stats"]')
    expect(stats.find('[data-test="profile-stats-word"]').text()).toContain('75%')
    expect(stats.findAll('[data-test^="profile-stats-"]')).toHaveLength(5)
  })

  it('shows the sign-in message to a guest', async () => {
    fetchMock.mockImplementation(() => Promise.resolve(jsonResponse(200, guest)))
    const router = createRouter({ history: createMemoryHistory(), routes: [] })
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="profile-locked"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="subscription-panel"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="profile-streaks"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="profile-stats"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="friends-list-card"]').exists()).toBe(false)
  })
})
