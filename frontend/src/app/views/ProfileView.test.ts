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

function mockSignedIn() {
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
}

/** A router on the profile page, at `path`. */
async function profileRouter(path = '/profile') {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/profile', component: { template: '<div />' } },
      { path: '/friends', component: { template: '<div />' } },
    ],
  })
  await router.push(path)
  await router.isReady()
  return router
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
  it('shows one section at a time from the menu: stats, streaks, badges, friends and the subscription', async () => {
    mockSignedIn()
    const router = await profileRouter()
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="profile-name"]').text()).toBe('Ana Pop')

    // Stats come first, alone.
    expect(wrapper.find('[data-test="profile-tab-stats"]').attributes('aria-selected')).toBe('true')
    const stats = wrapper.find('[data-test="profile-stats"]')
    expect(stats.find('[data-test="profile-stats-word"]').text()).toContain('75%')
    expect(stats.findAll('[data-test^="profile-stats-"]')).toHaveLength(5)
    expect(wrapper.find('[data-test="profile-streaks"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="badge-grid"]').exists()).toBe(false)

    await wrapper.find('[data-test="profile-tab-streaks"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="profile-stats"]').exists()).toBe(false)
    const streaks = wrapper.find('[data-test="profile-streaks"]')
    expect(streaks.find('[data-test="platform-streak"]').text()).toContain('4 zile')
    expect(streaks.find('[data-test="platform-streak"]').text()).toContain('Record: 9 zile')
    expect(streaks.find('[data-test="game-streak-word"]').text()).toContain('3 zile')
    expect(streaks.find('[data-test="game-streak-word"]').text()).toContain('5 zile')

    await wrapper.find('[data-test="profile-tab-badges"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="badge-grid"]').exists()).toBe(true)

    await wrapper.find('[data-test="profile-tab-friends"]').trigger('click')
    await flushPromises()
    const friends = wrapper.find('[data-test="friends-list-card"]')
    expect(friends.text()).toContain('Ion Pop')
    expect(friends.find('[data-test="manage-friends-link"]').attributes('href')).toBe('/friends')

    await wrapper.find('[data-test="profile-tab-subscription"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="subscription-panel"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="friends-list-card"]').exists()).toBe(false)
  })

  it('moves between the sections with the arrow keys', async () => {
    mockSignedIn()
    const router = await profileRouter()
    const wrapper = mountWithPlugins(ProfileView, {
      attachTo: document.body,
      global: { plugins: [router] },
    })
    await flushPromises()

    await wrapper.find('[data-test="profile-tab-stats"]').trigger('keydown', { key: 'ArrowDown' })
    await flushPromises()
    expect(wrapper.find('[data-test="profile-tab-streaks"]').attributes('aria-selected')).toBe(
      'true',
    )
    expect(document.activeElement).toBe(wrapper.find('[data-test="profile-tab-streaks"]').element)

    await wrapper.find('[data-test="profile-tab-streaks"]').trigger('keydown', { key: 'End' })
    await flushPromises()
    expect(wrapper.find('[data-test="profile-panel-subscription"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('on a narrow screen folds the menu behind a button that names the open section', async () => {
    mockSignedIn()
    const router = await profileRouter()
    const wrapper = mountWithPlugins(ProfileView, {
      attachTo: document.body,
      global: { plugins: [router] },
    })
    await flushPromises()

    const toggle = wrapper.find('[data-test="profile-menu-toggle"]')
    expect(toggle.text()).toContain('Statistici')
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('#profile-menu').classes()).not.toContain('profile__menu--open')

    await toggle.trigger('click')
    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(wrapper.find('#profile-menu').classes()).toContain('profile__menu--open')

    // Picking a section folds the menu and puts the section on the button.
    await wrapper.find('[data-test="profile-tab-badges"]').trigger('click')
    await flushPromises()
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(toggle.text()).toContain('Insigne')
    expect(wrapper.find('[data-test="profile-panel-badges"]').exists()).toBe(true)

    // Escape folds it too, back on the button.
    await toggle.trigger('click')
    await wrapper.find('[data-test="profile-tab-badges"]').trigger('keydown', { key: 'Escape' })
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(document.activeElement).toBe(toggle.element)
    wrapper.unmount()
  })

  it('keeps the open section in the URL: a link opens it and Back returns to the one before', async () => {
    mockSignedIn()
    const router = await profileRouter('/profile?section=subscription')
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="subscription-panel"]').exists()).toBe(true)
    const tab = wrapper.find('[data-test="profile-tab-subscription"]')
    expect(tab.attributes('aria-selected')).toBe('true')
    // Only the open tab points at a panel; the others' panels aren't on the page.
    expect(tab.attributes('aria-controls')).toBe('profile-panel-subscription')
    expect(
      wrapper.find('[data-test="profile-tab-stats"]').attributes('aria-controls'),
    ).toBeUndefined()

    await wrapper.find('[data-test="profile-tab-badges"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/profile?section=badges')
    expect(wrapper.find('[data-test="badge-grid"]').exists()).toBe(true)

    // Statistici, the first, needs nothing in the URL.
    await wrapper.find('[data-test="profile-tab-stats"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/profile')

    router.back()
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/profile?section=badges')
    expect(wrapper.find('[data-test="badge-grid"]').exists()).toBe(true)
  })

  it('opens Statistici when the URL names no known section', async () => {
    mockSignedIn()
    const router = await profileRouter('/profile?section=nope')
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="profile-panel-stats"]').exists()).toBe(true)
  })

  it('shows the sign-in message to a guest', async () => {
    fetchMock.mockImplementation(() => Promise.resolve(jsonResponse(200, guest)))
    const router = await profileRouter()
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="profile-locked"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="subscription-panel"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="profile-streaks"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="profile-stats"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="friends-list-card"]').exists()).toBe(false)
  })
})
