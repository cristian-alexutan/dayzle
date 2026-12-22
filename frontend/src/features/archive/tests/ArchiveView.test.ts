import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import ArchiveView from '../views/ArchiveView.vue'

const fetchMock = vi.fn()

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function errorResponse(status: number, code: string) {
  return jsonResponse(status, { error: { code, message: code, details: null } })
}

async function mountArchive(response: Response, url = '/archive') {
  fetchMock.mockResolvedValueOnce(response)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/archive', component: ArchiveView },
      { path: '/login', component: { template: '<div />' } },
      { path: '/profile', component: { template: '<div />' } },
      { path: '/games/:game/archive/:day', component: { template: '<div />' } },
    ],
  })
  await router.push(url)
  const wrapper = mountWithPlugins(ArchiveView, { global: { plugins: [router] } })
  await flushPromises()
  return { wrapper, router }
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  localStorage.clear()
  fetchMock.mockReset()
  vi.unstubAllGlobals()
})

describe('ArchiveView', () => {
  it("shows the latest month with a dot per puzzle and the latest day's puzzles", async () => {
    const { wrapper } = await mountArchive(
      jsonResponse(200, [
        { game: 'word', date: '2026-11-07', status: 'completed' },
        { game: 'math', date: '2026-11-07', status: 'not_played' },
        { game: 'word', date: '2026-11-06', status: 'in_progress' },
      ]),
    )

    expect(wrapper.find('[data-test="month"]').text()).toBe('Noiembrie 2026')
    const day = wrapper.find('[data-test="day-2026-11-07"]')
    expect(day.attributes('aria-pressed')).toBe('true')
    expect(day.attributes('aria-label')).toContain('1 din 2 jucate')
    expect(day.findAll('.archive-cal__dot')).toHaveLength(2)
    expect(day.find('.archive-cal__dot--completed').exists()).toBe(true)
    // A day without puzzles can't be picked.
    expect(wrapper.find('[data-test="day-2026-11-05"]').attributes('disabled')).toBeDefined()

    expect(wrapper.find('[data-test="status-word-2026-11-07"]').text()).toBe('Jucat')
    // A finished puzzle is played once: it has no play button.
    expect(wrapper.find('[data-test="play-word-2026-11-07"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="play-math-2026-11-07"]').text()).toBe('Joacă')
  })

  it('lists the puzzles of the day the player picks', async () => {
    const { wrapper } = await mountArchive(
      jsonResponse(200, [
        { game: 'word', date: '2026-11-07', status: 'completed' },
        { game: 'word', date: '2026-11-06', status: 'in_progress' },
      ]),
    )

    await wrapper.find('[data-test="day-2026-11-06"]').trigger('click')

    expect(wrapper.find('[data-test="day-2026-11-06"]').attributes('aria-pressed')).toBe('true')
    expect(wrapper.find('[data-test="play-word-2026-11-06"]').text()).toBe('Continuă')
    expect(wrapper.find('[data-test="status-word-2026-11-07"]').exists()).toBe(false)
  })

  it('moves between the months that have puzzles', async () => {
    const { wrapper } = await mountArchive(
      jsonResponse(200, [
        { game: 'geo', date: '2026-11-02', status: 'not_played' },
        { game: 'geo', date: '2026-10-30', status: 'completed' },
      ]),
    )

    expect(wrapper.find('[data-test="next-month"]').attributes('disabled')).toBeDefined()
    await wrapper.find('[data-test="previous-month"]').trigger('click')

    expect(wrapper.find('[data-test="month"]').text()).toBe('Octombrie 2026')
    expect(wrapper.find('[data-test="day-2026-10-30"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="previous-month"]').attributes('disabled')).toBeDefined()
  })

  it('skips the months without a puzzle, across years', async () => {
    const { wrapper } = await mountArchive(
      jsonResponse(200, [
        { game: 'word', date: '2027-01-04', status: 'not_played' },
        { game: 'word', date: '2026-09-15', status: 'completed' },
      ]),
    )

    expect(wrapper.find('[data-test="month"]').text()).toBe('Ianuarie 2027')
    await wrapper.find('[data-test="previous-month"]').trigger('click')
    expect(wrapper.find('[data-test="month"]').text()).toBe('Septembrie 2026')
    await wrapper.find('[data-test="next-month"]').trigger('click')
    expect(wrapper.find('[data-test="month"]').text()).toBe('Ianuarie 2027')
  })

  it('opens the past puzzle of a game', async () => {
    const { wrapper, router } = await mountArchive(
      jsonResponse(200, [{ game: 'math', date: '2026-11-07', status: 'not_played' }]),
    )

    await wrapper.find('[data-test="play-math-2026-11-07"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/games/math/archive/2026-11-07')
  })

  it('asks the backend for one game when the page is filtered', async () => {
    await mountArchive(jsonResponse(200, []), '/archive?game=geo')

    expect(fetchMock.mock.calls[0]![0]).toContain('/subscriptions/archive/?game=geo')
  })

  it('shows the sign-in message to a guest', async () => {
    const { wrapper } = await mountArchive(errorResponse(401, 'authentication_required'))

    expect(wrapper.find('[data-test="locked-signIn"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="filter-all"]').exists()).toBe(false)
  })

  it('shows the subscribe message to a user without a subscription', async () => {
    const { wrapper } = await mountArchive(errorResponse(403, 'insufficient_tier'))

    expect(wrapper.find('[data-test="locked-subscribe"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="locked-message"]').text()).toBe('Arhiva este pentru abonați')
  })

  it('says so when there are no past puzzles', async () => {
    const { wrapper } = await mountArchive(jsonResponse(200, []))

    expect(wrapper.find('[data-test="archive-empty"]').exists()).toBe(true)
  })
})
