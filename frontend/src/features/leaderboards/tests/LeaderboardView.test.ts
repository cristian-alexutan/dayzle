import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import { leaderboardRoutes } from '../routes'
import type { Leaderboard, LeaderboardRow } from '../types'
import LeaderboardView from '../views/LeaderboardView.vue'

const fetchMock = vi.fn()

// The real routes (redirect, game names), with the page loaded up front instead of on first
// visit: loading it lazily inside the first test can take longer than its timeout under load.
const [redirect, page] = leaderboardRoutes
const routes: RouteRecordRaw[] = [
  redirect!,
  { path: page!.path, name: page!.name, component: LeaderboardView, props: true },
]

function row(rank: number, name: string, fields: Partial<LeaderboardRow> = {}): LeaderboardRow {
  return {
    rank,
    name,
    solved: true,
    score: 0,
    duration_ms: 65_000,
    given_up: false,
    is_me: false,
    ...fields,
  }
}

function board(fields: Partial<Leaderboard> = {}): Leaderboard {
  return {
    game: 'trivia',
    date: '2026-12-06',
    signed_in: false,
    total: 0,
    entries: [],
    me: null,
    ...fields,
  }
}

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

async function mountAt(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      ...routes,
      { path: '/login', component: { template: '<div data-test="login-page" />' } },
    ],
  })
  await router.push(path)
  await router.isReady()
  const App = { template: '<RouterView />' }
  const wrapper = mountWithPlugins(App, { global: { plugins: [router] } })
  await flushPromises()
  return { wrapper, router }
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
})

describe('LeaderboardView', () => {
  it('opens the first game from /leaderboards', async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, board({ game: 'word' })))

    const { router } = await mountAt('/leaderboards')

    expect(router.currentRoute.value.fullPath).toBe('/leaderboards/word')
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/leaderboards/word/today/', expect.anything())
  })

  it("shows today's ranked players with the viewer's row highlighted", async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(
        200,
        board({
          signed_in: true,
          total: 2,
          entries: [row(1, 'Dan', { score: 5 }), row(2, 'Ana P.', { score: 3.5, is_me: true })],
          me: row(2, 'Ana P.', { score: 3.5, is_me: true }),
        }),
      ),
    )

    const { wrapper } = await mountAt('/leaderboards/trivia')

    const rows = wrapper.findAll('[data-test="leaderboard-row"]')
    expect(rows).toHaveLength(2)
    expect(rows[0]!.text()).toContain('Dan')
    expect(rows[0]!.text()).toContain('5 puncte')
    expect(rows[1]!.attributes('aria-current')).toBe('true')
    expect(rows[1]!.text()).toContain('3,5 puncte')
    expect(rows[1]!.text()).toContain('(tu)')
    expect(wrapper.find('[data-test="leaderboard-me-below"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="leaderboard-guest-note"]').exists()).toBe(false)
  })

  it("shows the viewer's own row under the top when it isn't in it", async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(
        200,
        board({
          signed_in: true,
          total: 12,
          entries: [row(1, 'Dan', { score: 5 })],
          me: row(12, 'Ana P.', { score: 1, is_me: true }),
        }),
      ),
    )

    const { wrapper } = await mountAt('/leaderboards/trivia')

    const me = wrapper.find('[data-test="leaderboard-me-below"]')
    expect(me.exists()).toBe(true)
    expect(me.text()).toContain('12')
    expect(me.text()).toContain('Ana P.')
  })

  it('shows every game by points and time, and loads the board of the game picked', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, board({ game: 'word', entries: [row(1, 'Dan', { score: 4 })] })),
    )
    const { wrapper, router } = await mountAt('/leaderboards/word')

    let rows = wrapper.findAll('[data-test="leaderboard-row"]')
    expect(rows[0]!.text()).toContain('4 puncte')
    expect(rows[0]!.text()).toContain('1:05')

    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        200,
        board({ game: 'logic', entries: [row(1, 'Dan', { score: 1, duration_ms: 95_000 })] }),
      ),
    )
    await router.push('/leaderboards/logic')
    await flushPromises()

    rows = wrapper.findAll('[data-test="leaderboard-row"]')
    expect(rows[0]!.text()).toContain('1 punct')
    expect(rows[0]!.text()).toContain('1:35')
    expect(fetchMock).toHaveBeenLastCalledWith(
      '/api/v1/leaderboards/logic/today/',
      expect.anything(),
    )
  })

  it('marks given-up games and shows a dash for a missing time', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(
        200,
        board({
          game: 'logic',
          entries: [
            row(1, 'Dan', { score: 600 }),
            row(2, 'Ana', { score: 0, duration_ms: null, given_up: true, solved: false }),
          ],
        }),
      ),
    )

    const { wrapper } = await mountAt('/leaderboards/logic')

    const rows = wrapper.findAll('[data-test="leaderboard-row"]')
    expect(rows[0]!.find('[data-test="gave-up"]').exists()).toBe(false)
    expect(rows[1]!.find('[data-test="gave-up"]').text()).toBe('a renunțat')
    expect(rows[1]!.text()).toContain('—')
  })

  it('tells guests the board is empty and how to get on it', async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, board()))

    const { wrapper } = await mountAt('/leaderboards/math')

    expect(wrapper.find('[data-test="leaderboard-empty"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="leaderboard-guest-note"]').exists()).toBe(true)
  })

  it('asks guests to sign in on the Friends tab, and comes back after', async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, board()))
    const { wrapper } = await mountAt('/leaderboards/geo')

    await wrapper.find('[data-test="leaderboard-scope-friends"]').trigger('click')

    expect(wrapper.find('[data-test="sign-in-prompt"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="sign-in-link"]').attributes('href')).toBe(
      '/login?next=/leaderboards/geo',
    )
    expect(wrapper.find('[data-test="leaderboard-table"]').exists()).toBe(false)
  })

  it('shows signed-in players that the Friends tab is on its way', async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, board({ signed_in: true })))
    const { wrapper } = await mountAt('/leaderboards/geo')

    await wrapper.find('[data-test="leaderboard-scope-friends"]').trigger('click')

    expect(wrapper.find('[data-test="leaderboard-friends-soon"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="sign-in-prompt"]').exists()).toBe(false)
  })

  it('offers a retry when the board fails to load', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(500, {}))
    const { wrapper } = await mountAt('/leaderboards/trivia')

    expect(wrapper.text()).toContain('Clasamentul nu a putut fi încărcat.')

    fetchMock.mockResolvedValueOnce(jsonResponse(200, board({ entries: [row(1, 'Dan')] })))
    await wrapper.find('button:not([role="tab"])').trigger('click')
    await flushPromises()

    expect(wrapper.findAll('[data-test="leaderboard-row"]')).toHaveLength(1)
  })

  it('does not match a game that does not exist', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes: leaderboardRoutes })

    expect(router.resolve('/leaderboards/chess').matched).toHaveLength(0)
  })
})
