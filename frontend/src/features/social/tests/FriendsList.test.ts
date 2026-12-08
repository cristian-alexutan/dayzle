import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import FriendsList from '../components/FriendsList.vue'

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

afterEach(() => {
  vi.restoreAllMocks()
})

function mountFriendsList(showManageLink = false) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/friends', component: { template: '<div />' } },
    ],
  })
  return mountWithPlugins(FriendsList, {
    props: { showManageLink },
    global: { plugins: [router] },
  })
}

describe('FriendsList', () => {
  it('renders accepted friends and optional manage link for the profile page', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          jsonResponse(200, {
            friends: [
              { id: 2, username: 'maria', display_name: 'Maria Popescu' },
              { id: 3, username: 'david', display_name: 'David B' },
            ],
          }),
        ),
      ),
    )

    const wrapper = mountFriendsList(true)
    await flushPromises()

    expect(wrapper.find('[data-test="friends-list"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="friend-item-2"]').text()).toContain('Maria Popescu')
    expect(wrapper.find('[data-test="friend-item-3"]').text()).toContain('@david')
    expect(wrapper.find('[data-test="manage-friends-link"]').attributes('href')).toBe('/friends')
    wrapper.unmount()
  })

  it('shows empty state when the user has no friends yet', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(jsonResponse(200, { friends: [] }))),
    )

    const wrapper = mountFriendsList()
    await flushPromises()

    expect(wrapper.find('[data-test="friends-empty"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="manage-friends-link"]').exists()).toBe(false)
    wrapper.unmount()
  })
})
