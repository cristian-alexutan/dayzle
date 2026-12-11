import { type DOMWrapper, flushPromises, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import type { MathPractice } from '../types'
import MathGameView from '../views/MathGameView.vue'

const fetchMock = vi.fn()

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function makePractice(overrides: Partial<MathPractice> = {}): MathPractice {
  return {
    status: 'in_progress',
    target: 253,
    numbers: [1, 2, 3, 25, 50, 100],
    max_steps: 5,
    steps: [],
    final_result: null,
    distance: null,
    operations: null,
    solved: null,
    score: null,
    solution: null,
    min_operations: null,
    difficulty: null,
    hints: 0,
    hint_steps: [],
    hint_penalty: 100,
    given_up: false,
    ...overrides,
  }
}

const finished = makePractice({
  status: 'completed',
  steps: [{ left: 100, op: '+', right: 3, result: 103 }],
  final_result: 103,
  distance: 150,
  operations: 1,
  solved: false,
  score: 200,
  solution: [
    { left: 100, op: '*', right: 2, result: 200 },
    { left: 50, op: '+', right: 3, result: 53 },
    { left: 200, op: '+', right: 53, result: 253 },
  ],
  min_operations: 3,
  difficulty: 'hard',
})

async function mountPractice(firstResponse: Response) {
  fetchMock.mockResolvedValueOnce(firstResponse)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/login', component: { template: '<div />' } },
    ],
  })
  const wrapper = mountWithPlugins(MathGameView, {
    props: { practice: true },
    attachTo: document.body,
    global: { plugins: [router] },
  })
  await flushPromises()
  await new Promise((resolve) => setTimeout(resolve))
  return wrapper
}

async function tap(element: DOMWrapper<Element>) {
  await element.trigger('click')
  await flushPromises()
}

const tile = (wrapper: VueWrapper, text: string) =>
  wrapper.findAll('[data-test="tile"]').find((item) => item.text().trim() === text)!

const urls = () => fetchMock.mock.calls.map(([url]) => url)

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
  vi.useRealTimers()
  document.body.innerHTML = ''
})

describe('MathGameView in practice', () => {
  it('plays the practice board, with no date and no clock', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, makePractice({ steps: [{ left: 100, op: '+', right: 3, result: 103 }] })),
    )

    await tap(tile(wrapper, '100'))
    await tap(wrapper.find('[data-test="operator-add"]'))
    await tap(tile(wrapper, '3'))
    await vi.advanceTimersByTimeAsync(60_000)

    expect(urls()).toEqual([
      '/api/v1/games/math/practice/',
      '/api/v1/games/math/practice/progress/',
    ])
    expect(wrapper.text()).toContain('Numărăl · Antrenament')
    expect(wrapper.find('[data-test="subtitle"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('starts a new puzzle in the middle of a game', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice({ target: 512 })))

    await tap(wrapper.find('[data-test="new-puzzle"]'))

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/math/practice/new/')
    expect(fetchMock.mock.calls[1]![1].method).toBe('POST')
    expect(wrapper.text()).toContain('512')
    wrapper.unmount()
  })

  it('asks before a new puzzle drops a game in progress', async () => {
    const wrapper = await mountPractice(
      jsonResponse(200, makePractice({ steps: [{ left: 100, op: '+', right: 3, result: 103 }] })),
    )
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice({ target: 512 })))

    await tap(wrapper.find('[data-test="new-puzzle"]'))
    expect(fetchMock).toHaveBeenCalledTimes(1)
    document.body.querySelector<HTMLElement>('[data-test="new-game-confirm"]')!.click()
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/math/practice/new/')
    wrapper.unmount()
  })

  it('gives up the practice after the confirmation', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        200,
        makePractice({ status: 'completed', solved: false, score: 0, given_up: true }),
      ),
    )

    await tap(wrapper.find('[data-test="give-up"]'))
    document.body.querySelector<HTMLElement>('[data-test="give-up-confirm"]')!.click()
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/math/practice/give-up/')
    expect(wrapper.find('[data-test="give-up"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('shows the subscribers-only message when the subscription ends mid-game', async () => {
    const forbidden = () =>
      jsonResponse(403, { error: { code: 'insufficient_tier', message: 'x', details: null } })
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(forbidden()).mockResolvedValueOnce(forbidden())

    await tap(wrapper.find('[data-test="hint"]'))

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      '/api/v1/games/math/practice/',
      '/api/v1/games/math/practice/hint/',
      '/api/v1/games/math/practice/',
    ])
    expect(wrapper.find('[data-test="locked-subscribe"]').text()).toContain('doar pentru abonați')
    wrapper.unmount()
  })

  it('shows the result without a time and plays again from it', async () => {
    const wrapper = await mountPractice(jsonResponse(200, finished))
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice()))

    expect(document.body.textContent).toContain('Greu')
    expect(document.body.querySelector('.result-card__time')).toBeNull()
    expect(wrapper.find('[data-test="play-again"]').exists()).toBe(true)
    document.body.querySelector<HTMLElement>('[data-test="result-play-again"]')!.click()
    await flushPromises()

    expect(urls()).toContain('/api/v1/games/math/practice/new/')
    expect(document.body.querySelector('[data-test="result-play-again"]')).toBeNull()
    expect(wrapper.find('[data-test="finish"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('asks a guest to sign in to practice', async () => {
    const wrapper = await mountPractice(
      jsonResponse(401, {
        error: { code: 'authentication_required', message: 'x', details: null },
      }),
    )

    expect(wrapper.find('[data-test="locked-signIn"]').text()).toContain(
      'Autentifică-te ca să te antrenezi',
    )
    wrapper.unmount()
  })

  it("never shows the daily game's badges on a practice result", async () => {
    const wrapper = await mountPractice(jsonResponse(200, finished))

    expect(fetchMock.mock.calls.some(([url]) => String(url).includes('/badges/'))).toBe(false)
    expect(document.body.querySelector('[data-test="earned-badges"]')).toBeNull()
    wrapper.unmount()
  })
})
