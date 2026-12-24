import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import GroupsGameView from '../views/GroupsGameView.vue'
import { errorResponse, groups, jsonResponse, makeGame } from './fixtures'

const fetchMock = vi.fn()

async function mountView(firstResponse: Response) {
  fetchMock.mockResolvedValueOnce(firstResponse)
  const wrapper = mountWithPlugins(GroupsGameView)
  await flushPromises()
  return wrapper
}

type Wrapper = Awaited<ReturnType<typeof mountView>>

function tiles(wrapper: Wrapper) {
  return wrapper.findAll('[data-test="board-word"]')
}

async function pick(wrapper: Wrapper, picked: string[]) {
  for (const word of picked) {
    await tiles(wrapper)
      .find((tile) => tile.text() === word)!
      .trigger('click')
  }
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  fetchMock.mockReset()
  vi.unstubAllGlobals()
})

describe('GroupsGameView', () => {
  it('shows a spinner while loading', () => {
    fetchMock.mockReturnValueOnce(new Promise(() => {}))
    const wrapper = mountWithPlugins(GroupsGameView)
    expect(wrapper.find('[data-test="loading"]').exists()).toBe(true)
  })

  it('shows the 16 words and 4 mistakes left', async () => {
    const wrapper = await mountView(jsonResponse(200, makeGame()))

    expect(fetchMock.mock.calls[0]![0]).toBe('/api/v1/games/groups/today/')
    expect(tiles(wrapper)).toHaveLength(16)
    expect(wrapper.find('[data-test="mistakes"]').text()).toContain('4 greșeli rămase')
    expect(wrapper.find('[data-test="submit"]').attributes('disabled')).toBeDefined()
  })

  it('lets the player pick at most 4 words, then submits them', async () => {
    const wrapper = await mountView(jsonResponse(200, makeGame()))
    await pick(wrapper, groups[0]!.words)

    expect(
      tiles(wrapper).filter((tile) => tile.attributes('aria-pressed') === 'true'),
    ).toHaveLength(4)
    const fifth = tiles(wrapper).find((tile) => tile.text() === 'NAI')!
    expect(fifth.attributes('disabled')).toBeDefined()

    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        200,
        makeGame({
          found: [groups[0]!],
          guesses: [{ words: [...groups[0]!.words].sort(), correct: true, one_away: false }],
        }),
      ),
    )
    await wrapper.find('[data-test="submit"]').trigger('click')
    await flushPromises()

    const [url, init] = fetchMock.mock.calls[1]!
    expect(url).toBe('/api/v1/games/groups/today/guess/')
    expect(JSON.parse(init.body)).toEqual({ words: groups[0]!.words })
    expect(wrapper.find('[data-test="group-1"]').text()).toContain('Râuri')
    expect(tiles(wrapper)).toHaveLength(12)
    expect(tiles(wrapper).some((tile) => tile.attributes('aria-pressed') === 'true')).toBe(false)
  })

  it('says when a wrong guess was one word away and keeps the selection', async () => {
    const wrapper = await mountView(jsonResponse(200, makeGame()))
    const picked = [...groups[0]!.words.slice(0, 3), 'NAI']
    await pick(wrapper, picked)
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        200,
        makeGame({
          mistakes: 1,
          guesses: [{ words: [...picked].sort(), correct: false, one_away: true }],
        }),
      ),
    )

    await wrapper.find('[data-test="submit"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-test="notice"]').text()).toBe('Aproape! Îți mai lipsește un cuvânt.')
    expect(wrapper.find('[data-test="mistakes"]').text()).toContain('3 greșeli rămase')
    expect(
      tiles(wrapper).filter((tile) => tile.attributes('aria-pressed') === 'true'),
    ).toHaveLength(4)
  })

  it('tells the player they already tried the same 4 words', async () => {
    const wrapper = await mountView(jsonResponse(200, makeGame()))
    await pick(wrapper, ['OLT', 'MUREȘ', 'NAI', 'CIMPOI'])
    fetchMock.mockResolvedValueOnce(errorResponse(409, 'already_guessed'))

    await wrapper.find('[data-test="submit"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[data-test="notice"]').text()).toBe('Ai încercat deja aceste cuvinte.')
  })

  it('deselects and shuffles without sending anything', async () => {
    const wrapper = await mountView(jsonResponse(200, makeGame()))
    await pick(wrapper, ['OLT', 'NAI'])

    await wrapper.find('[data-test="deselect"]').trigger('click')
    await wrapper.find('[data-test="shuffle"]').trigger('click')

    expect(tiles(wrapper).some((tile) => tile.attributes('aria-pressed') === 'true')).toBe(false)
    expect(
      tiles(wrapper)
        .map((tile) => tile.text())
        .sort(),
    ).toEqual(groups.flatMap((group) => group.words).sort())
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('shows every group and the score once the game is over', async () => {
    const wrapper = await mountView(
      jsonResponse(
        200,
        makeGame({
          status: 'completed',
          found: [groups[1]!],
          mistakes: 4,
          score: 5,
          solved: false,
          duration_ms: 95_000,
          solution: groups,
        }),
      ),
    )

    expect(wrapper.find('[data-test="board"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="result-title"]').text()).toBe('Ai rămas fără greșeli.')
    expect(wrapper.find('[data-test="result"]').text()).toContain('5/100')
    for (const level of [1, 2, 3, 4]) {
      expect(wrapper.find(`[data-test="group-${level}"]`).exists()).toBe(true)
    }
    expect(wrapper.find('[data-test="group-1"]').text()).toContain('Negăsit')
    expect(wrapper.find('[data-test="group-2"]').text()).not.toContain('Negăsit')
  })

  it('says when there is no board today', async () => {
    const wrapper = await mountView(errorResponse(404, 'no_puzzle'))

    expect(wrapper.find('[data-test="no-puzzle"]').exists()).toBe(true)
  })
})
