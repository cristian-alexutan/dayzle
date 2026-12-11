import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import type { WordPractice } from '../types'
import WordGameView from '../views/WordGameView.vue'

const fetchMock = vi.fn()

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function makePractice(overrides: Partial<WordPractice> = {}): WordPractice {
  return {
    status: 'in_progress',
    word_length: 5,
    max_attempts: 6,
    guesses: [],
    hints: [],
    hint_penalty: 2,
    answer: null,
    solved: null,
    score: null,
    given_up: false,
    ...overrides,
  }
}

const munte = {
  word: 'munte',
  colors: ['correct', 'correct', 'correct', 'correct', 'correct'],
} as WordPractice['guesses'][number]

const finished = makePractice({
  status: 'completed',
  guesses: [munte],
  answer: 'munte',
  solved: true,
  score: 6,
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
  const wrapper = mountWithPlugins(WordGameView, {
    props: { practice: true },
    attachTo: document.body,
    global: { plugins: [router] },
  })
  await flushPromises()
  document.body.querySelector<HTMLElement>('[data-test="how-to-play-close"]')?.click()
  await flushPromises()
  return wrapper
}

function urls() {
  return fetchMock.mock.calls.map(([url]) => url)
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  localStorage.clear()
  fetchMock.mockReset()
  vi.unstubAllGlobals()
  vi.useRealTimers()
  document.body.innerHTML = ''
})

describe('WordGameView in practice', () => {
  it('plays the practice board, not the daily one', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice({ guesses: [munte] })))

    for (const key of Array.from('munte')) {
      window.dispatchEvent(new KeyboardEvent('keydown', { key }))
    }
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', cancelable: true }))
    await flushPromises()

    expect(urls()).toEqual(['/api/v1/games/word/practice/', '/api/v1/games/word/practice/guess/'])
    expect(wrapper.text()).toContain('Cuvântăl · Antrenament')
    expect(wrapper.findAll('[data-test="tile"]')[0]!.text()).toBe('m')
    wrapper.unmount()
  })

  it('does not run the clock', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))

    await vi.advanceTimersByTimeAsync(60_000)

    expect(urls()).toEqual(['/api/v1/games/word/practice/'])
    wrapper.unmount()
  })

  it('starts a new word right away before the first guess', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice()))

    await wrapper.find('[data-test="new-word"]').trigger('click')
    await flushPromises()

    expect(document.body.querySelector('[data-test="new-game-dialog"]')).toBeNull()
    expect(urls()).toContain('/api/v1/games/word/practice/new/')
    wrapper.unmount()
  })

  it('asks before a new word drops a game in progress', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice({ guesses: [munte] })))
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice()))

    await wrapper.find('[data-test="new-word"]').trigger('click')
    await flushPromises()
    expect(urls()).toEqual(['/api/v1/games/word/practice/'])
    document.body.querySelector<HTMLElement>('[data-test="new-game-confirm"]')!.click()
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/word/practice/new/')
    expect(fetchMock.mock.calls[1]![1].method).toBe('POST')
    expect(wrapper.findAll('[data-test="tile"]')[0]!.text()).toBe('')
    wrapper.unmount()
  })

  it('offers to play again from the result and starts a fresh board', async () => {
    const wrapper = await mountPractice(jsonResponse(200, finished))
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice()))

    const playAgain = document.body.querySelector<HTMLElement>('[data-test="result-play-again"]')
    expect(playAgain).not.toBeNull()
    playAgain!.click()
    await flushPromises()

    expect(urls()).toContain('/api/v1/games/word/practice/new/')
    expect(document.body.querySelector('[data-test="result-play-again"]')).toBeNull()
    expect(wrapper.find('[data-test="play-again"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="new-word"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('keeps a play again button under a finished board', async () => {
    const wrapper = await mountPractice(jsonResponse(200, finished))

    expect(wrapper.find('[data-test="play-again"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it("never shows the daily game's badges on a practice result", async () => {
    const wrapper = await mountPractice(jsonResponse(200, finished))

    expect(urls().some((url) => url.includes('/badges/'))).toBe(false)
    expect(document.body.querySelector('[data-test="earned-badges"]')).toBeNull()
    wrapper.unmount()
  })

  it('gives up the practice after the confirmation and shows the word', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice({ guesses: [munte] })))
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        200,
        makePractice({
          status: 'completed',
          guesses: [munte],
          answer: 'carte',
          solved: false,
          score: 0,
          given_up: true,
        }),
      ),
    )

    await wrapper.find('[data-test="give-up"]').trigger('click')
    await flushPromises()
    document.body.querySelector<HTMLElement>('[data-test="give-up-confirm"]')!.click()
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/word/practice/give-up/')
    expect(wrapper.find('[data-test="play-again"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('shows the subscribers-only message when the subscription ends mid-game', async () => {
    const forbidden = () =>
      jsonResponse(403, { error: { code: 'insufficient_tier', message: 'x', details: null } })
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(forbidden()).mockResolvedValueOnce(forbidden())

    await wrapper.find('[data-test="hint"]').trigger('click')
    await flushPromises()

    expect(urls()).toEqual([
      '/api/v1/games/word/practice/',
      '/api/v1/games/word/practice/hint/',
      '/api/v1/games/word/practice/',
    ])
    expect(wrapper.find('[data-test="locked-subscribe"]').text()).toContain('doar pentru abonați')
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
})
