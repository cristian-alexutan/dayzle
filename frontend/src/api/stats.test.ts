import { flushPromises } from '@vue/test-utils'
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp } from 'vue'

import { guestResponse, jsonResponse, makeStreaks } from '@/tests/streaks'

import { ApiError } from './http'
import { fetchGameStats, fetchStreaks, streaksKey, useGameStreakQuery } from './stats'

afterEach(() => vi.unstubAllGlobals())

describe('fetchStreaks', () => {
  it("returns the signed-in player's streaks", async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(200, makeStreaks())))

    expect(await fetchStreaks()).toEqual(makeStreaks())
  })

  it('returns null for a guest, who has no streaks', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(guestResponse()))

    expect(await fetchStreaks()).toBeNull()
  })

  it('still fails on other errors', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(500, {})))

    await expect(fetchStreaks()).rejects.toBeInstanceOf(ApiError)
  })
})

describe('fetchGameStats', () => {
  it("returns the signed-in player's stats, or null for a guest", async () => {
    const stats = { word: { played: 2, win_rate: 50, avg_attempts: 4 } }
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(jsonResponse(200, stats)))
    expect(await fetchGameStats()).toEqual(stats)

    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(guestResponse()))
    expect(await fetchGameStats()).toBeNull()
  })
})

describe('useGameStreakQuery', () => {
  function run(queryClient: QueryClient, enabled = true) {
    let streak!: ReturnType<typeof useGameStreakQuery>
    const app = createApp({
      setup() {
        streak = useGameStreakQuery('word', enabled)
        return () => null
      },
    })
    app.use(VueQueryPlugin, { queryClient })
    app.mount(document.createElement('div'))
    return { streak, app }
  }

  it('waits for fresh streaks instead of showing ones cached before the game was finished', async () => {
    const queryClient = new QueryClient()
    queryClient.setQueryData(streaksKey, makeStreaks())
    const fresh = makeStreaks({ games: { ...makeStreaks().games, word: { current: 4, best: 5 } } })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(200, fresh)))

    const { streak, app } = run(queryClient)
    expect(streak.value).toBeUndefined()

    await flushPromises()
    expect(streak.value).toEqual({ current: 4, best: 5 })
    app.unmount()
  })

  it('is null for a guest', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(guestResponse()))

    const { streak, app } = run(new QueryClient())
    await flushPromises()

    expect(streak.value).toBeNull()
    app.unmount()
  })

  it('asks for nothing when off, as in a practice game', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)

    const { streak, app } = run(new QueryClient(), false)
    await flushPromises()

    expect(fetchMock).not.toHaveBeenCalled()
    expect(streak.value).toBeUndefined()
    app.unmount()
  })
})
