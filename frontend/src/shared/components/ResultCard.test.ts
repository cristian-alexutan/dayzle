import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import ResultCard from './ResultCard.vue'

describe('ResultCard', () => {
  it('shows the result, details and time', () => {
    const wrapper = mountWithPlugins(ResultCard, {
      props: { result: '3/6', durationMs: 65_000 },
      slots: { default: 'carte' },
    })

    expect(wrapper.text()).toContain('3/6')
    expect(wrapper.text()).toContain('carte')
    expect(wrapper.text()).toContain('1:05')
    expect(wrapper.find('[data-test="result-leaderboard-link"]').exists()).toBe(false)
  })

  it("links to the game's leaderboard", async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:pathMatch(.*)*', component: { template: '<div />' } }],
    })
    const wrapper = mountWithPlugins(ResultCard, {
      props: { result: '5/5', durationMs: 1_000, game: 'trivia' },
      global: { plugins: [router] },
    })
    await router.isReady()

    const link = wrapper.find('[data-test="result-leaderboard-link"]')
    expect(link.attributes('href')).toBe('/leaderboards/trivia')
    expect(link.text()).toContain('Vezi clasamentul')
  })
})
