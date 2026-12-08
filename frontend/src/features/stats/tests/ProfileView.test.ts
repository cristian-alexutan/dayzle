import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import {
  guestResponse,
  jsonResponse,
  makeGameStats,
  makeStreaks,
  statsFetch,
} from '@/tests/streaks'
import { mountWithPlugins } from '@/tests/utils'

import ProfileView from '../views/ProfileView.vue'

afterEach(() => vi.unstubAllGlobals())

async function mountProfile(responses: { streaks: () => Response; games: () => Response }) {
  vi.stubGlobal('fetch', vi.fn().mockImplementation(statsFetch(responses)))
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
    const wrapper = await mountProfile({
      streaks: () => jsonResponse(200, makeStreaks()),
      games: () => jsonResponse(200, makeGameStats()),
    })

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

  it('shows the stats of all five games', async () => {
    const wrapper = await mountProfile({
      streaks: () => jsonResponse(200, makeStreaks()),
      games: () => jsonResponse(200, makeGameStats()),
    })

    for (const game of ['word', 'logic', 'math', 'trivia', 'geo']) {
      expect(wrapper.find(`[data-test="game-stats-${game}"]`).exists()).toBe(true)
    }
    expect(wrapper.find('[data-test="game-stats-word"]').text()).toContain('75%')
  })

  it('asks a guest to sign in instead of showing streaks and stats', async () => {
    const wrapper = await mountProfile({ streaks: guestResponse, games: guestResponse })

    const prompts = wrapper.findAll('[data-test="sign-in-prompt"]').map((prompt) => prompt.text())
    expect(prompts).toEqual([
      'Conectează-te ca să-ți păstrezi seria',
      'Conectează-te ca să-ți vezi statisticile',
    ])
    expect(wrapper.find('[data-test="profile-streaks"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="profile-stats"]').exists()).toBe(false)
  })
})
