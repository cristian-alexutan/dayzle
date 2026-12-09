import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import type { TriviaPractice } from '../types'
import TriviaGameView from '../views/TriviaGameView.vue'
import { answerTo, errorResponse, jsonResponse, questions } from './fixtures'

const fetchMock = vi.fn()

function makePractice(overrides: Partial<TriviaPractice> = {}): TriviaPractice {
  return {
    status: 'in_progress',
    questions,
    answers: [],
    hints: [],
    score: null,
    max_score: 5,
    solved: null,
    given_up: false,
    solution: null,
    ...overrides,
  }
}

const finished = makePractice({
  status: 'completed',
  answers: [1, 2, 3, 4, 5].map((id) => answerTo(id, id !== 3)),
  score: 4,
  solved: false,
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
  const wrapper = mountWithPlugins(TriviaGameView, {
    props: { practice: true },
    global: { plugins: [router] },
  })
  await flushPromises()
  return wrapper
}

const urls = () => fetchMock.mock.calls.map(([url]) => url)

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('TriviaGameView in practice', () => {
  it('answers the practice quiz, with no clock', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, makePractice({ answers: [answerTo(1, true)] })),
    )

    await wrapper.findAll('[data-test="answer-option"]')[0]!.trigger('click')
    await flushPromises()
    await vi.advanceTimersByTimeAsync(60_000)

    expect(urls()).toEqual([
      '/api/v1/games/trivia/practice/',
      '/api/v1/games/trivia/practice/answer/',
    ])
    expect(fetchMock.mock.calls[1]![1].body).toBe(JSON.stringify({ question: 1, choice: 11 }))
    expect(wrapper.text()).toContain('Trivia · Antrenament')
    expect(wrapper.find('[data-test="feedback"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('starts a new quiz in the middle of one', async () => {
    const wrapper = await mountPractice(
      jsonResponse(200, makePractice({ answers: [answerTo(1, true)] })),
    )
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice()))

    await wrapper.find('[data-test="new-quiz"]').trigger('click')
    await flushPromises()
    expect(fetchMock).toHaveBeenCalledTimes(1)
    document.body.querySelector<HTMLElement>('[data-test="new-game-confirm"]')!.click()
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/trivia/practice/new/')
    expect(fetchMock.mock.calls[1]![1].method).toBe('POST')
    expect(wrapper.text()).toContain('Question 1?')
    wrapper.unmount()
  })

  it('gives up the practice quiz after the confirmation', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        200,
        makePractice({
          status: 'completed',
          score: 0,
          solved: false,
          given_up: true,
          solution: [1, 2, 3, 4, 5].map((question) => ({
            question,
            correct_choice: question * 10,
          })),
        }),
      ),
    )

    await wrapper.find('[data-test="give-up"]').trigger('click')
    await flushPromises()
    document.body.querySelector<HTMLElement>('[data-test="give-up-confirm"]')!.click()
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/trivia/practice/give-up/')
    expect(wrapper.find('[data-test="give-up"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('shows the subscribers-only message when the subscription ends mid-quiz', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock
      .mockResolvedValueOnce(errorResponse(403, 'insufficient_tier'))
      .mockResolvedValueOnce(errorResponse(403, 'insufficient_tier'))

    await wrapper.find('[data-test="new-quiz"]').trigger('click')
    await flushPromises()

    expect(urls()).toEqual([
      '/api/v1/games/trivia/practice/',
      '/api/v1/games/trivia/practice/new/',
      '/api/v1/games/trivia/practice/',
    ])
    expect(wrapper.find('[data-test="locked-subscribe"]').text()).toContain('doar pentru abonați')
    wrapper.unmount()
  })

  it('shows the result without a time and plays again from it', async () => {
    const wrapper = await mountPractice(jsonResponse(200, finished))
    fetchMock.mockResolvedValueOnce(jsonResponse(200, makePractice()))

    expect(wrapper.find('[data-test="result"]').exists()).toBe(true)
    expect(wrapper.find('.result-card__time').exists()).toBe(false)
    expect(wrapper.find('.trivia-result__comeback').exists()).toBe(false)
    await wrapper.find('[data-test="play-again"]').trigger('click')
    await flushPromises()

    expect(urls()).toContain('/api/v1/games/trivia/practice/new/')
    expect(wrapper.find('[data-test="result"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('Question 1?')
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

  it('says so when there are too few questions for a new practice quiz', async () => {
    const wrapper = await mountPractice(jsonResponse(200, makePractice()))
    fetchMock.mockResolvedValueOnce(errorResponse(404, 'no_puzzle'))

    await wrapper.find('[data-test="new-quiz"]').trigger('click')
    await flushPromises()

    expect(urls()).toEqual(['/api/v1/games/trivia/practice/', '/api/v1/games/trivia/practice/new/'])
    expect(wrapper.find('[data-test="answer-error"]').text()).toContain('destule întrebări')
    wrapper.unmount()
  })
})
