import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import GameStreak from './GameStreak.vue'

function mountStreak(streak: { current: number; best: number } | null | undefined) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:any(.*)*', component: { template: '<div />' } }],
  })
  return mountWithPlugins(GameStreak, { props: { streak }, global: { plugins: [router] } })
}

describe('GameStreak', () => {
  it("shows the game's current streak", () => {
    const wrapper = mountStreak({ current: 3, best: 5 })

    expect(wrapper.find('[data-test="streak-badge"]').text()).toBe('3 zile')
    expect(wrapper.find('[data-test="sign-in-prompt"]').exists()).toBe(false)
  })

  it('asks a guest to sign in instead', () => {
    const wrapper = mountStreak(null)

    const prompt = wrapper.find('[data-test="sign-in-prompt"]')
    expect(prompt.text()).toBe('Conectează-te ca să-ți păstrezi seria')
    expect(prompt.attributes('href')).toContain('/login')
    expect(wrapper.find('[data-test="streak-badge"]').exists()).toBe(false)
  })

  it('shows nothing while the streaks load', () => {
    expect(mountStreak(undefined).find('[data-test="game-streak"]').exists()).toBe(false)
  })
})
