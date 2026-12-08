import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { guestResponse, jsonResponse, makeStreaks } from '@/tests/streaks'
import { mountWithPlugins } from '@/tests/utils'

import ProfileView from '../views/ProfileView.vue'

afterEach(() => vi.unstubAllGlobals())

async function mountProfile(response: Response) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:any(.*)*', component: { template: '<div />' } }],
  })
  const wrapper = mountWithPlugins(ProfileView, { global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}

describe('ProfileView', () => {
  it('shows the daily streak and every game with its current and best streak', async () => {
    const wrapper = await mountProfile(jsonResponse(200, makeStreaks()))

    const platform = wrapper.find('[data-test="platform-streak"]')
    expect(platform.text()).toContain('4 zile')
    expect(platform.text()).toContain('Record: 9 zile')
    const word = wrapper.find('[data-test="game-streak-word"]')
    expect(word.text()).toContain('Cuvântăl')
    expect(word.text()).toContain('3 zile')
    expect(word.text()).toContain('5 zile')
    for (const game of ['logic', 'math', 'trivia', 'geo']) {
      expect(wrapper.find(`[data-test="game-streak-${game}"]`).exists()).toBe(true)
    }
  })

  it('asks a guest to sign in instead of showing streaks', async () => {
    const wrapper = await mountProfile(guestResponse())

    expect(wrapper.find('[data-test="sign-in-prompt"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="profile-streaks"]').exists()).toBe(false)
  })
})
