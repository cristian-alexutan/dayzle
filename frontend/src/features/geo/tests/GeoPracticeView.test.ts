import { flushPromises, type VueWrapper } from '@vue/test-utils'
import Select from 'primevue/select'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import GeoMap from '../components/GeoMap.vue'
import type { GeoGame, GeoPractice, Region } from '../types'
import GeoGameView from '../views/GeoGameView.vue'
import {
  afterFirstGuess,
  cluj,
  errorResponse,
  finishedGame,
  jsonResponse,
  newGame,
} from './fixtures'

const fetchMock = vi.fn()

const stubs = { GeoMap: true, StreetViewPanorama: true }

const zalau: Region = {
  key: 'zalau',
  name: 'Zalău',
  bounds: { south: 47.165, west: 23.02, north: 47.21, east: 23.1 },
  has_daily_game: false,
}

function practiceOf({ date, duration_ms, ...practice }: GeoGame): GeoPractice {
  void date
  void duration_ms
  return practice
}

const fresh = practiceOf(newGame)
const finished = practiceOf(finishedGame)
const inZalau: GeoPractice = { ...fresh, region: zalau, panorama_id: 'pano-z1' }

type Reply = Response | (() => Response)

/** Answers each request from `replies` by method and path; the regions always load. */
function serve(replies: Record<string, Reply[]>) {
  fetchMock.mockImplementation((url: string, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${url}`
    if (key === 'GET /api/v1/games/geo/regions/')
      return Promise.resolve(jsonResponse(200, [cluj, zalau]))
    const reply = replies[key]?.shift()
    if (!reply) return new Promise(() => {})
    return Promise.resolve(typeof reply === 'function' ? reply() : reply)
  })
}

async function mountPractice() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/login', component: { template: '<div />' } },
    ],
  })
  const wrapper = mountWithPlugins(GeoGameView, {
    props: { practice: true },
    attachTo: document.body,
    global: { stubs, plugins: [router] },
  })
  await flushPromises()
  return wrapper
}

function calls() {
  return fetchMock.mock.calls
    .map(([url, init]) => `${init?.method ?? 'GET'} ${url}`)
    .filter((call) => !call.endsWith('/regions/'))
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
})

afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
  vi.useRealTimers()
  document.body.innerHTML = ''
})

describe('GeoGameView in practice', () => {
  it('plays the practice game, with no clock', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    serve({
      'GET /api/v1/games/geo/practice/': [jsonResponse(200, fresh)],
      'POST /api/v1/games/geo/practice/guess/': [
        jsonResponse(200, {
          ...fresh,
          current_round: 2,
          results: finishedGame.results.slice(0, 1),
        }),
      ],
    })
    const wrapper = await mountPractice()

    await click(wrapper, '[data-test="open-map"]')
    wrapper.findComponent(GeoMap).vm.$emit('place', { lat: 46.77, lng: 23.6 })
    await flushPromises()
    await click(wrapper, '[data-test="guess"]')
    await vi.advanceTimersByTimeAsync(60_000)

    expect(wrapper.text()).toContain('Antrenament')
    expect(calls()).toEqual([
      'GET /api/v1/games/geo/practice/',
      'POST /api/v1/games/geo/practice/guess/',
    ])
    wrapper.unmount()
  })

  it('offers every region and starts a new game in the one picked', async () => {
    serve({
      'GET /api/v1/games/geo/practice/': [jsonResponse(200, fresh)],
      'POST /api/v1/games/geo/practice/new/': [jsonResponse(200, inZalau)],
    })
    const wrapper = await mountPractice()
    const select = wrapper.findComponent(Select)

    expect(select.props('options')).toEqual([cluj, zalau])
    expect(select.props('modelValue')).toBe('cluj-napoca')

    select.vm.$emit('update:modelValue', 'zalau')
    await flushPromises()

    const [, init] = fetchMock.mock.calls.find(([url]) => url.endsWith('/practice/new/'))!
    expect(JSON.parse(init.body)).toEqual({ region: 'zalau' })
    expect(wrapper.findComponent(Select).props('modelValue')).toBe('zalau')
    wrapper.unmount()
  })

  it('starts a new game in the same region', async () => {
    serve({
      'GET /api/v1/games/geo/practice/': [jsonResponse(200, fresh)],
      'POST /api/v1/games/geo/practice/new/': [jsonResponse(200, { ...fresh, panorama_id: 'x' })],
    })
    const wrapper = await mountPractice()

    await click(wrapper, '[data-test="new-game"]')

    const [, init] = fetchMock.mock.calls.find(([url]) => url.endsWith('/practice/new/'))!
    expect(JSON.parse(init.body)).toEqual({})
    wrapper.unmount()
  })

  it('asks before another region drops a game in progress', async () => {
    serve({
      'GET /api/v1/games/geo/practice/': [jsonResponse(200, practiceOf(afterFirstGuess))],
      'POST /api/v1/games/geo/practice/new/': [jsonResponse(200, inZalau)],
    })
    const wrapper = await mountPractice()

    wrapper.findComponent(Select).vm.$emit('update:modelValue', 'zalau')
    await flushPromises()
    expect(calls()).not.toContain('POST /api/v1/games/geo/practice/new/')
    document.body.querySelector<HTMLElement>('[data-test="new-game-confirm"]')!.click()
    await flushPromises()

    const [, init] = fetchMock.mock.calls.find(([url]) => url.endsWith('/practice/new/'))!
    expect(JSON.parse(init.body)).toEqual({ region: 'zalau' })
    wrapper.unmount()
  })

  it('says so when the region picked has too few places', async () => {
    serve({
      'GET /api/v1/games/geo/practice/': [jsonResponse(200, fresh)],
      'POST /api/v1/games/geo/practice/new/': [errorResponse(404, 'no_puzzle')],
    })
    const wrapper = await mountPractice()

    wrapper.findComponent(Select).vm.$emit('update:modelValue', 'zalau')
    await flushPromises()

    expect(wrapper.find('[data-test="practice-error"]').text()).toContain('destule locuri')
    expect(wrapper.findComponent(Select).props('modelValue')).toBe('cluj-napoca')
    wrapper.unmount()
  })

  it('lets the player pick a region when the default one has too few places', async () => {
    serve({
      'GET /api/v1/games/geo/practice/': [errorResponse(404, 'no_puzzle')],
      'POST /api/v1/games/geo/practice/new/': [jsonResponse(200, inZalau)],
    })
    const wrapper = await mountPractice()

    expect(wrapper.find('[data-test="no-puzzle"]').exists()).toBe(true)
    wrapper.findComponent(Select).vm.$emit('update:modelValue', 'zalau')
    await flushPromises()

    expect(wrapper.find('[data-test="no-puzzle"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="round"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('shows the result without a time and plays again from it', async () => {
    serve({
      'GET /api/v1/games/geo/practice/': [jsonResponse(200, finished)],
      'POST /api/v1/games/geo/practice/new/': [jsonResponse(200, fresh)],
    })
    const wrapper = await mountPractice()

    expect(wrapper.find('[data-test="result"]').text()).not.toContain('Timp')
    await click(wrapper, '[data-test="play-again"]')

    expect(calls()).toContain('POST /api/v1/games/geo/practice/new/')
    expect(wrapper.find('[data-test="result"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="round"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('gives up the practice after the confirmation', async () => {
    serve({
      'GET /api/v1/games/geo/practice/': [jsonResponse(200, fresh)],
      'POST /api/v1/games/geo/practice/give-up/': [
        jsonResponse(200, { ...finished, given_up: true, solved: false }),
      ],
    })
    const wrapper = await mountPractice()

    await click(wrapper, '[data-test="give-up"]')
    document.body.querySelector<HTMLElement>('[data-test="give-up-confirm"]')!.click()
    await flushPromises()

    expect(calls()).toContain('POST /api/v1/games/geo/practice/give-up/')
    expect(wrapper.find('[data-test="result"]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('says practice is for subscribers', async () => {
    serve({ 'GET /api/v1/games/geo/practice/': [errorResponse(403, 'insufficient_tier')] })
    const wrapper = await mountPractice()

    expect(wrapper.find('[data-test="locked-subscribe"]').text()).toContain('doar pentru abonați')
    expect(wrapper.find('[data-test="practice-bar"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('asks a guest to sign in to practice', async () => {
    serve({ 'GET /api/v1/games/geo/practice/': [errorResponse(401, 'authentication_required')] })
    const wrapper = await mountPractice()

    expect(wrapper.find('[data-test="locked-signIn"]').text()).toContain(
      'Autentifică-te ca să te antrenezi',
    )
    wrapper.unmount()
  })

  it("never shows the daily game's badges on a practice result", async () => {
    serve({ 'GET /api/v1/games/geo/practice/': [jsonResponse(200, finished)] })
    const wrapper = await mountPractice()

    expect(wrapper.find('[data-test="result"]').exists()).toBe(true)
    expect(fetchMock.mock.calls.some(([url]) => String(url).includes('/badges/'))).toBe(false)
    expect(wrapper.find('[data-test="earned-badges"]').exists()).toBe(false)
    wrapper.unmount()
  })
})
