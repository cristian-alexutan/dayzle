import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import {
  guestResponse,
  jsonResponse,
  makeGameStats,
  makeStreaks,
  statsFetch,
} from '@/tests/streaks'
import { mountWithPlugins } from '@/tests/utils'

import HomeView from './HomeView.vue'

const fetchMock = vi.fn()

beforeEach(() => {
  fetchMock.mockReset()
  fetchMock.mockImplementation(async () => guestResponse())
  vi.stubGlobal('fetch', fetchMock)
})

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
      { path: '/games/logic', component: { template: '<div />' } },
      { path: '/games/math', component: { template: '<div />' } },
      { path: '/games/trivia', component: { template: '<div />' } },
      { path: '/games/geo', component: { template: '<div />' } },
      { path: '/login', component: { template: '<div />' } },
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

  it("shows a signed-in player's daily streak and each game's streak", async () => {
    fetchMock.mockImplementation(
      statsFetch({
        streaks: () => jsonResponse(200, makeStreaks()),
        games: () => jsonResponse(200, makeGameStats()),
      }),
    )
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    expect(wrapper.find('[data-test="platform-streak"]').text()).toContain('4 zile')
    expect(wrapper.find('[data-test="game-streak-word"]').text()).toBe('3 zile')
    expect(wrapper.find('[data-test="game-streak-geo"]').text()).toBe('0 zile')
    expect(wrapper.find('[data-test="sign-in-prompt"]').exists()).toBe(false)
  })

  it('asks a guest to sign in to keep a streak, with no streak on the cards', async () => {
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    expect(wrapper.find('[data-test="sign-in-prompt"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="platform-streak"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="game-streak-word"]').exists()).toBe(false)
  })

  it("opens a panel with the game's stats from its card", async () => {
    fetchMock.mockImplementation(
      statsFetch({
        streaks: () => jsonResponse(200, makeStreaks()),
        games: () => jsonResponse(200, makeGameStats()),
      }),
    )
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()
    expect(wrapper.find('[data-test="game-stats-word"]').exists()).toBe(false)

    const toggle = wrapper.find('[data-test="game-stats-toggle-word"]')
    await toggle.trigger('click')

    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(wrapper.find('[data-test="game-stats-word"]').text()).toContain('75%')
    expect(wrapper.find('[data-test="game-stats-logic"]').exists()).toBe(false)
  })

  it("asks a guest to sign in to see a game's stats", async () => {
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    await wrapper.find('[data-test="game-stats-toggle-math"]').trigger('click')

    const card = wrapper.find('[data-test="game-card-math"]')
    expect(card.find('[data-test="sign-in-prompt"]').text()).toBe(
      'Conectează-te ca să-ți vezi statisticile',
    )
    expect(card.find('[data-test="game-stats-math"]').exists()).toBe(false)
  })
})
