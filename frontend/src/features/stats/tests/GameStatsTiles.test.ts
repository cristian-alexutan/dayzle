import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { guestResponse, jsonResponse, makeGameStats, statsFetch } from '@/tests/streaks'
import { mountWithPlugins } from '@/tests/utils'

import GameStatsTiles from '../components/GameStatsTiles.vue'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('GameStatsTiles', () => {
  it("shows a signed-in player's stats for the game as tiles", async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(
        statsFetch({
          streaks: guestResponse,
          games: () => jsonResponse(200, makeGameStats()),
        }),
      ),
    )
    const wrapper = mountWithPlugins(GameStatsTiles, { props: { game: 'word' } })
    await flushPromises()

    const list = wrapper.find('[data-test="game-stats-word"]')
    expect(list.classes()).toContain('game-stats-list--tiles')
    expect(list.text()).toContain('75%')
  })

  it('shows nothing for a guest', async () => {
    vi.stubGlobal('fetch', vi.fn(statsFetch({ streaks: guestResponse, games: guestResponse })))
    const wrapper = mountWithPlugins(GameStatsTiles, { props: { game: 'word' } })
    await flushPromises()

    expect(wrapper.find('[data-test="game-stats-word"]').exists()).toBe(false)
  })
})
