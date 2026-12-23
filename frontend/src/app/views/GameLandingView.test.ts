import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { SessionState } from '@/features/auth'
import type { GameKey } from '@/shared/games'
import { mountWithPlugins } from '@/tests/utils'

import type { DailyStatus } from '../api/dailyStatus'
import GameLandingView from './GameLandingView.vue'

const fetchSessionMock = vi.fn<() => Promise<SessionState>>()

vi.mock('@/features/auth/api/endpoints', () => ({
  fetchSession: () => fetchSessionMock(),
  loginWithGoogle: vi.fn(),
  logoutSession: vi.fn(),
}))

const fetchMock = vi.fn()

const guest: SessionState = { is_authenticated: false, guest_id: 'g-1', user: null }

function withTier(tier: 'user' | 'subscriber' | 'admin'): SessionState {
  return {
    is_authenticated: true,
    guest_id: 'g-1',
    user: {
      id: 1,
      username: 'ana',
      email: 'ana@example.com',
      first_name: 'Ana',
      last_name: 'Pop',
      display_name: 'Ana Pop',
      is_subscriber: tier === 'subscriber',
      tier,
    },
  }
}

const NOW = new Date('2026-12-08T10:00:00Z')
// Midnight in Romania (UTC+2 in winter): 12 hours away.
const NEXT = '2026-12-08T22:00:00Z'

function status(overrides: Partial<DailyStatus> = {}): DailyStatus {
  return {
    status: 'not_started',
    next_puzzle_at: NEXT,
    solved: null,
    given_up: null,
    score: null,
    duration_ms: null,
    guesses: null,
    ...overrides,
  }
}

function jsonResponse(body: unknown, statusCode = 200) {
  return new Response(JSON.stringify(body), {
    status: statusCode,
    headers: { 'Content-Type': 'application/json' },
  })
}

async function mountLanding(
  game: GameKey,
  daily: DailyStatus,
  session: SessionState = guest,
  statusCode = 200,
) {
  fetchSessionMock.mockResolvedValue(session)
  fetchMock.mockImplementation(async () => jsonResponse(daily, statusCode))
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/games/:game', component: GameLandingView, props: true },
      { path: '/games/:game/play', component: { template: '<div />' } },
      { path: '/games/:game/practice', component: { template: '<div />' } },
      { path: '/archive', component: { template: '<div />' } },
    ],
  })
  await router.push(`/games/${game}`)
  await router.isReady()
  const wrapper = mountWithPlugins(GameLandingView, {
    props: { game },
    global: { plugins: [router] },
  })
  await flushPromises()
  return { wrapper, router }
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] })
  vi.setSystemTime(NOW)
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  vi.useRealTimers()
  fetchMock.mockReset()
  fetchSessionMock.mockReset()
  vi.unstubAllGlobals()
})

describe('GameLandingView', () => {
  it("shows the game's name, rules, Start and a locked Practice and archive for a guest", async () => {
    const { wrapper, router } = await mountLanding('word', status())

    expect(fetchMock.mock.calls[0]![0]).toBe('/api/v1/results/word/today/')
    expect(wrapper.find('[data-test="landing-title"]').text()).toBe('Cuvântăl')
    expect(wrapper.find('[data-test="rules-word"]').exists()).toBe(true)
    // Locked, but they still lead to the pages that say how to sign in or subscribe.
    expect(wrapper.find('[data-test="landing-practice-locked"]').text()).toContain(
      'Antrenamentul și arhiva sunt pentru abonați',
    )
    const practice = wrapper.find('[data-test="landing-practice"]')
    expect(practice.attributes('href')).toBe('/games/word/practice')
    expect(practice.find('.pi-lock').exists()).toBe(true)
    expect(practice.attributes('aria-describedby')).toBe('landing-locked-note')
    const archive = wrapper.find('[data-test="landing-archive"]')
    expect(archive.attributes('href')).toBe('/archive?game=word')
    expect(archive.find('.pi-lock').exists()).toBe(true)

    const start = wrapper.find('[data-test="landing-start"]')
    expect(start.text()).toBe('Începe')
    await start.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/games/word/play')
  })

  it.each([
    ['guest', guest],
    ['subscriber', withTier('subscriber')],
  ] as const)(
    'shows Practice grayed out, with a tooltip, in a game without practice (%s)',
    async (_name, session) => {
      const { wrapper, router } = await mountLanding('trivia', status(), session)

      expect(wrapper.find('[data-test="landing-practice"]').exists()).toBe(false)
      const practice = wrapper.find('[data-test="landing-practice-unavailable"]')
      expect(practice.element.tagName).toBe('BUTTON')
      expect(practice.attributes('aria-disabled')).toBe('true')
      expect(practice.attributes('aria-describedby')).toBe('landing-no-practice')
      expect(wrapper.find('#landing-no-practice').text()).toBe(
        'Acest joc nu are mod de antrenament',
      )
      expect(wrapper.find('[data-test="landing-archive"]').attributes('href')).toBe(
        '/archive?game=trivia',
      )

      await practice.trigger('click')
      await flushPromises()
      expect(router.currentRoute.value.path).toBe('/games/trivia')
    },
  )

  it('says only the archive is for subscribers in a game without practice', async () => {
    const { wrapper } = await mountLanding('trivia', status())

    expect(wrapper.find('[data-test="landing-practice-locked"]').text()).toContain(
      'Arhiva e pentru abonați',
    )
  })

  it('says Continue while the game is in progress', async () => {
    const { wrapper } = await mountLanding('word', status({ status: 'in_progress' }))

    expect(wrapper.find('[data-test="landing-start"]').text()).toBe('Continuă')
    expect(wrapper.find('[data-test="landing-result"]').exists()).toBe(false)
  })

  it('replaces Start with the result and the time to the next puzzle once finished', async () => {
    const finished = status({ status: 'completed', solved: true, score: 4, guesses: 3 })
    const { wrapper } = await mountLanding('word', { ...finished, duration_ms: 95_000 })

    expect(wrapper.find('[data-test="landing-start"]').exists()).toBe(false)
    const result = wrapper.find('[data-test="landing-result"]')
    expect(result.text()).toContain('Ai jucat puzzle-ul de azi')
    expect(result.text()).toContain('Ghicit în 3/6 încercări')
    expect(result.text()).toContain('Timp: 1:35')
    expect(wrapper.find('[data-test="landing-next"]').text()).toBe('Următorul puzzle în 12:00:00')

    await vi.advanceTimersByTimeAsync(61_000)
    expect(wrapper.find('[data-test="landing-next"]').text()).toBe('Următorul puzzle în 11:58:59')
  })

  it('shows a failed game as not solved', async () => {
    const { wrapper } = await mountLanding(
      'word',
      status({ status: 'completed', solved: false, given_up: false, score: 0, guesses: 6 }),
    )

    expect(wrapper.find('[data-test="landing-result"]').text()).toContain('Nerezolvat')
  })

  it('says when the player gave up, and still shows the time to the next puzzle', async () => {
    const { wrapper } = await mountLanding(
      'math',
      status({ status: 'completed', solved: false, given_up: true, score: 0 }),
    )

    expect(wrapper.find('[data-test="landing-start"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="landing-result"]').text()).toContain('Ai renunțat')
    expect(wrapper.find('[data-test="landing-next"]').text()).toContain('12:00:00')
  })

  it("shows each game's score out of its maximum, Trivia in whole and half points", async () => {
    const { wrapper } = await mountLanding(
      'trivia',
      status({ status: 'completed', solved: false, score: 7 }),
    )

    expect(wrapper.find('[data-test="landing-result"]').text()).toContain('3,5 / 5 puncte')
  })

  it('loads the new day when the countdown reaches zero', async () => {
    const finished = status({ status: 'completed', solved: true, score: 900 })
    await mountLanding('math', { ...finished, next_puzzle_at: '2026-12-08T10:00:02Z' })
    fetchMock.mockResolvedValue(jsonResponse(status({ next_puzzle_at: '2026-12-09T22:00:00Z' })))

    await vi.advanceTimersByTimeAsync(3_000)
    await flushPromises()

    const statusCalls = fetchMock.mock.calls.filter(([url]) => String(url).includes('/results/'))
    expect(statusCalls).toHaveLength(2)
  })

  it('still offers Start when the status cannot be loaded', async () => {
    const failure = { error: { code: 'server_error', message: 'Boom', details: null } }
    const { wrapper } = await mountLanding('geo', failure as unknown as DailyStatus, guest, 500)

    expect(wrapper.find('[data-test="landing-start"]').text()).toBe('Începe')
    expect(wrapper.find('[data-test="landing-status-error"]').exists()).toBe(true)
  })

  it.each(['subscriber', 'admin'] as const)('opens Practice for a %s', async (tier) => {
    const { wrapper, router } = await mountLanding('math', status(), withTier(tier))

    expect(wrapper.find('[data-test="landing-practice-locked"]').exists()).toBe(false)
    await wrapper.find('[data-test="landing-practice"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/games/math/practice')
  })

  it.each(['subscriber', 'admin'] as const)("opens the game's archive for a %s", async (tier) => {
    const { wrapper, router } = await mountLanding('math', status(), withTier(tier))

    await wrapper.find('[data-test="landing-archive"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/archive?game=math')
  })

  it('shows Practice locked to a normal user, leading to the page that offers subscribing', async () => {
    const { wrapper, router } = await mountLanding('math', status(), withTier('user'))

    expect(wrapper.find('[data-test="landing-practice-locked"]').exists()).toBe(true)
    const practice = wrapper.find('[data-test="landing-practice"]')
    expect(practice.find('.pi-lock').exists()).toBe(true)
    await practice.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/games/math/practice')
  })
})
