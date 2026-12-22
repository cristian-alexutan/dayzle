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
const signedIn = statsFetch({
  streaks: () => jsonResponse(200, makeStreaks()),
  games: () => jsonResponse(200, makeGameStats()),
})
const guest = statsFetch({ streaks: guestResponse, games: guestResponse })

beforeEach(() => {
  fetchMock.mockReset()
  fetchMock.mockImplementation(guest)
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
      { path: '/games/word/practice', component: { template: '<div />' } },
      { path: '/games/logic', component: { template: '<div />' } },
      { path: '/games/logic/practice', component: { template: '<div />' } },
      { path: '/games/math', component: { template: '<div />' } },
      { path: '/games/math/practice', component: { template: '<div />' } },
      { path: '/games/trivia', component: { template: '<div />' } },
      { path: '/games/trivia/practice', component: { template: '<div />' } },
      { path: '/games/geo/practice', component: { template: '<div />' } },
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

  it('offers only the way into each game: practice and the archive are on its landing page', async () => {
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    for (const key of ['word', 'logic', 'math', 'trivia', 'geo']) {
      expect(wrapper.find(`[data-test="game-play-${key}"]`).attributes('href')).toBe(
        `/games/${key}`,
      )
      expect(wrapper.find(`[data-test="game-practice-${key}"]`).exists()).toBe(false)
      expect(wrapper.find(`[data-test="game-archive-${key}"]`).exists()).toBe(false)
    }
  })

  it("shows a signed-in player's daily streak and each game's streak", async () => {
    fetchMock.mockImplementation(signedIn)
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    const streak = wrapper.find('[data-test="platform-streak"]').text()
    expect(streak).toContain('4zile la rând')
    expect(streak).toContain('Record: 9 zile')
    expect(wrapper.find('[data-test="game-streak-word"]').text()).toBe('3 zile')
    expect(wrapper.find('[data-test="game-streak-geo"]').text()).toBe('0 zile')
    expect(wrapper.find('[data-test="streak-sign-in"]').exists()).toBe(false)
  })

  it('asks a guest to sign in to keep a streak, with no streak on the cards', async () => {
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    expect(wrapper.find('[data-test="streak-sign-in"]').text()).toContain(
      'Conectează-te ca să-ți păstrezi seria',
    )
    expect(wrapper.find('[data-test="platform-streak"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="game-streak-word"]').exists()).toBe(false)
  })

  it("opens a panel with the game's stats from its card", async () => {
    fetchMock.mockImplementation(signedIn)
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
    expect(card.find('[data-test="locked-signIn"]').text()).toContain(
      'Conectează-te ca să-ți vezi statisticile',
    )
    expect(card.find('[data-test="game-stats-math"]').exists()).toBe(false)
  })
  it("shows each game's status today and how many games are done", async () => {
    const statuses: Record<string, unknown> = {
      word: { status: 'completed', solved: true, given_up: false, score: 4, guesses: 4 },
      logic: { status: 'not_started' },
      math: { status: 'in_progress' },
      trivia: { status: 'completed', solved: true, given_up: false, score: 7, guesses: null },
      geo: { status: 'completed', solved: false, given_up: true, score: 0, guesses: null },
    }
    fetchMock.mockImplementation(async (url: string) => {
      const match = /\/results\/(\w+)\/today\//.exec(url)
      if (match) {
        const body = { next_puzzle_at: '2026-12-23T00:00:00+02:00', duration_ms: 1000 }
        return jsonResponse(200, { ...body, ...(statuses[match[1]!] as object) })
      }
      return guest(url)
    })
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    expect(wrapper.find('[data-test="game-status-word"]').text()).toBe('Ghicit 4/6')
    expect(wrapper.find('[data-test="game-status-logic"]').text()).toBe('Nejucat')
    expect(wrapper.find('[data-test="game-status-math"]').text()).toBe('În desfășurare')
    expect(wrapper.find('[data-test="game-status-trivia"]').text()).toBe('3,5/5 corecte')
    expect(wrapper.find('[data-test="game-status-geo"]').text()).toBe('Abandonat')
    expect(wrapper.find('[data-test="game-play-word"]').text()).toBe('Vezi rezultatul')
    expect(wrapper.find('[data-test="game-play-math"]').text()).toBe('Continuă')
    expect(wrapper.find('[data-test="game-play-logic"]').text()).toBe('Joacă')
    expect(wrapper.find('[data-test="home-progress"]').text()).toContain('3 din 5 gata')
  })

  it('greets a signed-in player by their first name', async () => {
    fetchMock.mockImplementation(async (url: string) => {
      if (url.includes('/accounts/me/')) {
        return jsonResponse(200, {
          is_authenticated: true,
          guest_id: 'g',
          user: {
            id: 1,
            username: 'ana',
            email: '',
            first_name: 'Ana',
            last_name: 'Pop',
            display_name: 'Ana Pop',
            is_subscriber: false,
            tier: 'user',
          },
        })
      }
      return signedIn(url)
    })
    const { wrapper, router } = mountHome()
    await router.isReady()
    await flushPromises()

    expect(wrapper.find('[data-test="home-title"]').text()).toBe('Bună, Ana!')
  })
})
