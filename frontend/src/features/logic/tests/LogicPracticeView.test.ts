import { flushPromises, type VueWrapper } from '@vue/test-utils'
import Select from 'primevue/select'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import type { LogicGame, LogicPractice } from '../types'
import LogicGameView from '../views/LogicGameView.vue'
import { makeGame } from './fixtures'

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

function makePractice(overrides: Partial<LogicGame> = {}): LogicPractice {
  const { date, ...practice } = makeGame(overrides)
  void date
  return practice
}

const finished = makePractice({
  status: 'completed',
  solved: true,
  score: 820,
  duration_ms: 95_000,
  elapsed_ms: 95_000,
  suns: [[0, 0]],
  solution: [[0, 0]],
})

/** Answers each request from `replies` by method and path; others never answer. */
function serve(replies: Record<string, Response[]>) {
  fetchMock.mockImplementation((url: string, init?: RequestInit) => {
    const reply = replies[`${init?.method ?? 'GET'} ${url}`]?.shift()
    return reply ? Promise.resolve(reply) : new Promise(() => {})
  })
}

function calls() {
  return fetchMock.mock.calls.map(([url, init]) => `${init?.method ?? 'GET'} ${url}`)
}

function bodyOf(call: string) {
  const index = calls().indexOf(call)
  const init = fetchMock.mock.calls[index]![1] as RequestInit
  return init.body ? JSON.parse(String(init.body)) : undefined
}

async function mountPractice() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/login', component: { template: '<div />' } },
    ],
  })
  const wrapper = mountWithPlugins(LogicGameView, {
    props: { practice: true },
    attachTo: document.body,
    global: { plugins: [router] },
  })
  await flushPromises()
  return wrapper
}

async function click(wrapper: VueWrapper, selector: string) {
  await wrapper.find(selector).trigger('click')
  await flushPromises()
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
  vi.stubGlobal('matchMedia', () => ({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }))
  localStorage.setItem('dayzle.logic.tutorialSeen', 'yes')
})

afterEach(() => {
  localStorage.clear()
  fetchMock.mockReset()
  vi.unstubAllGlobals()
  vi.useRealTimers()
  document.body.innerHTML = ''
})

describe('LogicGameView in practice', () => {
  it('plays the practice grid, timed with practice heartbeats', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    serve({
      'GET /api/v1/games/logic/practice/': [jsonResponse(200, makePractice())],
      'POST /api/v1/games/logic/practice/cell/': [
        jsonResponse(200, {
          rejected: false,
          conflicts: [],
          game: makePractice({ marks: [[0, 1]] }),
        }),
      ],
      'POST /api/v1/results/logic/practice/heartbeat/': [new Response(null, { status: 204 })],
    })
    const wrapper = await mountPractice()

    expect(wrapper.text()).toContain('Sunspots · Antrenament')
    await wrapper.findAll('[data-test="cell"]')[1]!.trigger('click')
    await flushPromises()
    await vi.advanceTimersByTimeAsync(15_000)

    expect(calls()).toContain('POST /api/v1/games/logic/practice/cell/')
    expect(calls()).toContain('POST /api/v1/results/logic/practice/heartbeat/')
    expect(calls().some((call) => call.includes('/today/'))).toBe(false)
    expect(wrapper.find('[data-test="hint"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="give-up"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('starts a grid of the size the player picks', async () => {
    serve({
      'GET /api/v1/games/logic/practice/': [jsonResponse(200, makePractice())],
      'POST /api/v1/games/logic/practice/new/': [
        jsonResponse(
          200,
          makePractice({
            size: 3,
            regions: [
              [0, 1, 2],
              [0, 1, 2],
              [0, 1, 2],
            ],
          }),
        ),
      ],
    })
    const wrapper = await mountPractice()

    wrapper.findComponent(Select).vm.$emit('update:modelValue', 7)
    await flushPromises()

    expect(bodyOf('POST /api/v1/games/logic/practice/new/')).toEqual({ size: 7 })
    expect(wrapper.findAll('[data-test="cell"]')).toHaveLength(9)
    wrapper.unmount()
  })

  it('a new grid keeps the size', async () => {
    serve({
      'GET /api/v1/games/logic/practice/': [jsonResponse(200, makePractice())],
      'POST /api/v1/games/logic/practice/new/': [jsonResponse(200, makePractice())],
    })
    const wrapper = await mountPractice()

    await click(wrapper, '[data-test="new-grid"]')

    expect(bodyOf('POST /api/v1/games/logic/practice/new/')).toEqual({})
    wrapper.unmount()
  })

  it('asks before a new grid drops a game in progress', async () => {
    serve({
      'GET /api/v1/games/logic/practice/': [jsonResponse(200, makePractice({ marks: [[0, 1]] }))],
      'POST /api/v1/games/logic/practice/new/': [jsonResponse(200, makePractice())],
    })
    const wrapper = await mountPractice()

    await click(wrapper, '[data-test="new-grid"]')
    expect(calls()).not.toContain('POST /api/v1/games/logic/practice/new/')
    ;(document.querySelector('[data-test="new-game-confirm"]') as HTMLElement).click()
    await flushPromises()

    expect(calls()).toContain('POST /api/v1/games/logic/practice/new/')
    wrapper.unmount()
  })

  it('plays again from the result, which shows the time', async () => {
    serve({
      'GET /api/v1/games/logic/practice/': [jsonResponse(200, finished)],
      'POST /api/v1/games/logic/practice/new/': [jsonResponse(200, makePractice())],
    })
    const wrapper = await mountPractice()

    expect(document.body.textContent).toContain('820/1000')
    expect(wrapper.find('[data-test="hint"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="give-up"]').exists()).toBe(false)
    ;(document.querySelector('[data-test="result-play-again"]') as HTMLElement).click()
    await flushPromises()

    expect(calls()).toContain('POST /api/v1/games/logic/practice/new/')
    expect(document.querySelector('[data-test="result-play-again"]')).toBeNull()
    expect(wrapper.find('[data-test="hint"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('says why when no grid could be made', async () => {
    serve({
      'GET /api/v1/games/logic/practice/': [jsonResponse(200, makePractice())],
      'POST /api/v1/games/logic/practice/new/': [errorResponse(404, 'no_puzzle')],
    })
    const wrapper = await mountPractice()

    await click(wrapper, '[data-test="new-grid"]')

    expect(wrapper.find('[data-test="practice-error"]').text()).toContain('grilă')
    wrapper.unmount()
  })

  it('tells players without a subscription that practice is for subscribers', async () => {
    serve({
      'GET /api/v1/games/logic/practice/': [errorResponse(403, 'insufficient_tier')],
    })
    const wrapper = await mountPractice()

    expect(wrapper.find('[data-test="locked-subscribe"]').text()).toContain('doar pentru abonați')
    expect(wrapper.find('[data-test="cell"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('asks a guest to sign in to practice', async () => {
    serve({
      'GET /api/v1/games/logic/practice/': [errorResponse(401, 'authentication_required')],
    })
    const wrapper = await mountPractice()

    expect(wrapper.find('[data-test="locked-signIn"]').text()).toContain(
      'Autentifică-te ca să te antrenezi',
    )
    wrapper.unmount()
  })

  it("never shows the daily game's badges on a practice result", async () => {
    serve({ 'GET /api/v1/games/logic/practice/': [jsonResponse(200, finished)] })
    const wrapper = await mountPractice()

    expect(fetchMock.mock.calls.some(([url]) => String(url).includes('/badges/'))).toBe(false)
    expect(document.body.querySelector('[data-test="earned-badges"]')).toBeNull()
    wrapper.unmount()
  })
})
