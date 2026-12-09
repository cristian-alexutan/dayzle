import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import HomeView from './HomeView.vue'

afterEach(() => {
  localStorage.clear()
  vi.unstubAllGlobals()
})

function mountHome() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: HomeView },
      { path: '/games/word', component: { template: '<div />' } },
      { path: '/games/word/practice', component: { template: '<div />' } },
      { path: '/games/logic', component: { template: '<div />' } },
      { path: '/games/logic/practice', component: { template: '<div />' } },
      { path: '/games/math', component: { template: '<div />' } },
      { path: '/games/math/practice', component: { template: '<div />' } },
      { path: '/games/trivia', component: { template: '<div />' } },
      { path: '/games/trivia/practice', component: { template: '<div />' } },
      { path: '/games/geo/practice', component: { template: '<div />' } },
      { path: '/games/geo', component: { template: '<div />' } },
    ],
  })
  return {
    router,
    wrapper: mountWithPlugins(HomeView, {
      global: { plugins: [router] },
    }),
  }
}

describe('HomeView', () => {
  it('renders cards for all five daily games with titles and descriptions', async () => {
    const { wrapper, router } = mountHome()
    await router.isReady()

    const expectedGames = [
      { key: 'word', title: 'Cuvântăl', path: '/games/word' },
      { key: 'logic', title: 'Sunspots', path: '/games/logic' },
      { key: 'math', title: 'Numărăl', path: '/games/math' },
      { key: 'trivia', title: 'Trivia', path: '/games/trivia' },
      { key: 'geo', title: 'RoGuesser', path: '/games/geo' },
    ]

    for (const game of expectedGames) {
      const card = wrapper.find(`[data-test="game-card-${game.key}"]`)
      expect(card.exists()).toBe(true)

      const link = wrapper.find(`[data-test="game-link-${game.key}"]`)
      expect(link.text()).toBe(game.title)
      expect(link.attributes('href')).toBe(game.path)

      const description = wrapper.find(`[data-test="game-description-${game.key}"]`)
      expect(description.text().length).toBeGreaterThan(10)
    }
  })

  it('navigates to the selected game when clicking its Play button', async () => {
    const { wrapper, router } = mountHome()
    await router.isReady()

    await wrapper.find('[data-test="game-play-word"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/games/word')
  })

  it.each([
    ['subscriber', true],
    ['admin', true],
    ['user', false],
  ])('shows the practice links only to subscribers and admins (tier: %s)', async (tier, shown) => {
    const session = {
      is_authenticated: true,
      guest_id: '11111111-1111-1111-1111-111111111111',
      user: {
        id: 1,
        username: 'ana',
        email: '',
        first_name: '',
        last_name: '',
        display_name: 'ana',
        is_subscriber: tier === 'subscriber',
        tier,
      },
    }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(session), {
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    )
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    const link = wrapper.find('[data-test="game-practice-word"]')
    expect(link.exists()).toBe(shown)
    if (shown) expect(link.attributes('href')).toBe('/games/word/practice')
    expect(wrapper.find('[data-test="game-practice-math"]').exists()).toBe(shown)
    expect(wrapper.find('[data-test="game-practice-trivia"]').exists()).toBe(shown)
    expect(wrapper.find('[data-test="game-practice-geo"]').exists()).toBe(shown)
    expect(wrapper.find('[data-test="game-practice-logic"]').exists()).toBe(shown)
  })
})
