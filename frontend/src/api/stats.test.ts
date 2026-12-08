import { afterEach, describe, expect, it, vi } from 'vitest'

import { guestResponse, jsonResponse, makeStreaks } from '@/tests/streaks'

import { ApiError } from './http'
import { fetchStreaks } from './stats'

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
