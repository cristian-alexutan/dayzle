import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { SessionState } from '@/features/auth'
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
  it('shows the name, the subscription and the badges of a signed-in player', async () => {
    fetchMock.mockImplementation((url: string) =>
      Promise.resolve(
        url.includes('/accounts/me/')
          ? jsonResponse(200, signedIn)
          : url.includes('/subscriptions/status/')
            ? jsonResponse(200, { is_subscriber: false, tier: 'user', has_archive_access: false })
            : jsonResponse(200, []),
      ),
    )
    const router = createRouter({ history: createMemoryHistory(), routes: [] })
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="profile-name"]').text()).toBe('Ana Pop')
    expect(wrapper.find('[data-test="subscription-panel"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="badge-grid"]').exists()).toBe(true)
  })

  it('shows the sign-in message to a guest', async () => {
    fetchMock.mockImplementation(() => Promise.resolve(jsonResponse(200, guest)))
    const router = createRouter({ history: createMemoryHistory(), routes: [] })
    const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
    await flushPromises()

    expect(wrapper.find('[data-test="profile-locked"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="subscription-panel"]').exists()).toBe(false)
  })
})
