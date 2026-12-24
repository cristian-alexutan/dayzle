import { flushPromises, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import type { BetweenGame, Guess } from '../types'
import BetweenGameView from '../views/BetweenGameView.vue'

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

function makeGame(overrides: Partial<BetweenGame> = {}): BetweenGame {
  return {
    date: '2026-12-24',
    status: 'in_progress',
    given_up: false,
    start: 'fascinator',
    end: 'furunculoză',
    range_side: 10000,
    max_attempts: 10,
    guesses: [],
    known_prefix: '',
    hints_used: 0,
    hint_penalty: 2,
    answer: null,
    solved: null,
    score: null,
    duration_ms: null,
    ...overrides,
  }
}

const fier: Guess = { word: 'fier', position: 'before', distance: 4321 }
const fluture: Guess = { word: 'fluture', position: 'after', distance: 2 }
const finished = makeGame({
  status: 'completed',
  solved: true,
  score: 9,
  duration_ms: 65_000,
  answer: 'floare',
  guesses: [fier, { word: 'floare', position: 'correct', distance: 0 }],
})

let wrapper: VueWrapper

async function mountView(response: Response, props = {}) {
  fetchMock.mockResolvedValueOnce(response)
  wrapper = mountWithPlugins(BetweenGameView, { attachTo: document.body, props })
  await flushPromises()
}

async function sendGuess(word: string, response: Response) {
  fetchMock.mockResolvedValueOnce(response)
  await wrapper.find('[data-test="guess-field"]').setValue(word)
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

const field = () => wrapper.find<HTMLInputElement>('[data-test="guess-field"]').element
/** Each row as "word distance". */
const texts = (selector: string) =>
  wrapper.findAll(selector).map((row) =>
    row
      .findAll('span')
      .map((part) => part.text())
      .join(' '),
  )
const rows = (side: 'before' | 'after') => texts(`[data-test="${side}"] [data-test="row"]`)

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
  // Requests a test doesn't answer (streaks, badges, heartbeats) stay pending.
  fetchMock.mockReturnValue(new Promise(() => {}))
})

afterEach(() => {
  wrapper.unmount()
  localStorage.clear()
  fetchMock.mockReset()
  vi.unstubAllGlobals()
  document.body.innerHTML = ''
})

describe('BetweenGameView', () => {
  it('starts with the two words, each about 10,000 words away', async () => {
    await mountView(jsonResponse(200, makeGame()))

    expect(rows('before')).toEqual(['fascinator ≈ 10.000 de cuvinte'])
    expect(rows('after')).toEqual(['furunculoză ≈ 10.000 de cuvinte'])
    expect(wrapper.find('[data-test="attempts"]').text()).toBe('Încercarea 1 din 10')
  })

  it('keeps every guess in alphabetical order, with its distance', async () => {
    const fulg: Guess = { word: 'fulg', position: 'after', distance: 900 }
    await mountView(jsonResponse(200, makeGame({ guesses: [fulg, fier, fluture] })))

    expect(rows('before')).toEqual(['fascinator ≈ 10.000 de cuvinte', 'fier 4.321 de cuvinte'])
    expect(rows('after')).toEqual([
      'fluture 2 cuvinte',
      'fulg 900 de cuvinte',
      'furunculoză ≈ 10.000 de cuvinte',
    ])
    expect(texts('.between-board__row--closest')).toEqual([
      'fier 4.321 de cuvinte',
      'fluture 2 cuvinte',
    ])
  })

  it('sends a guess and empties the field', async () => {
    await mountView(jsonResponse(200, makeGame()))
    await sendGuess(' fier ', jsonResponse(200, makeGame({ guesses: [fier] })))

    const [url, init] = fetchMock.mock.calls[1]!
    expect(url).toBe('/api/v1/games/between/today/guess/')
    expect(init.body).toBe(JSON.stringify({ guess: 'fier' }))
    expect(field().value).toBe('')
    expect(wrapper.find('[data-test="attempts"]').text()).toBe('Încercarea 2 din 10')
  })

  it.each([
    ['out_of_range', 'Cuvântul trebuie să fie între „fier” și „furunculoză”'],
    ['not_a_word', 'Cuvântul nu este în dicționar'],
    ['invalid', 'Scrie un singur cuvânt'],
  ])('explains a guess refused with %s and keeps it in the field', async (code, message) => {
    await mountView(jsonResponse(200, makeGame({ guesses: [fier] })))
    await sendGuess('sarpe', errorResponse(400, code))

    expect(wrapper.find('[data-test="message"]').text()).toContain(message)
    expect(field().value).toBe('sarpe')
  })

  it('does not send an empty guess', async () => {
    await mountView(jsonResponse(200, makeGame()))

    await wrapper.find('form').trigger('submit')

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('shows the letters a hint revealed', async () => {
    await mountView(jsonResponse(200, makeGame()))
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, makeGame({ known_prefix: 'fl', hints_used: 1 })),
    )
    await wrapper.find('[data-test="hint"]').trigger('click')
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toBe('/api/v1/games/between/today/hint/')
    expect(wrapper.find('[data-test="known-prefix"]').text()).toBe('Secretul începe cu fl…')
  })

  it('shows the secret and the result once finished', async () => {
    await mountView(jsonResponse(200, finished))

    expect(wrapper.find('[data-test="guess-field"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="board-answer"]').text()).toBe('floare')
    const dialog = document.body.textContent
    expect(dialog).toContain('Felicitări!')
    expect(dialog).toContain('2/10')
  })

  it('counts each hint as two guesses in the result', async () => {
    await mountView(jsonResponse(200, { ...finished, hints_used: 1 }))

    expect(document.body.textContent).toContain('4/10')
    expect(document.body.textContent).toContain('2 încercări · 1 indiciu')
  })

  it('says when there is no puzzle today', async () => {
    await mountView(errorResponse(404, 'no_puzzle'))

    expect(wrapper.find('[data-test="no-puzzle"]').exists()).toBe(true)
  })

  it('plays a practice round on its own endpoints', async () => {
    await mountView(jsonResponse(200, makeGame()), { practice: true })
    await sendGuess('fier', jsonResponse(200, makeGame({ guesses: [fier] })))

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      '/api/v1/games/between/practice/',
      '/api/v1/games/between/practice/guess/',
    ])
    expect(wrapper.find('[data-test="new-word"]').exists()).toBe(true)
  })
})
