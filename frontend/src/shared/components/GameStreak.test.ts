import { describe, expect, it } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import GameStreak from './GameStreak.vue'

function mountStreak(streak: { current: number; best: number } | null | undefined) {
  return mountWithPlugins(GameStreak, { props: { streak } })
}

describe('GameStreak', () => {
  it("shows the game's current streak", () => {
    const wrapper = mountStreak({ current: 3, best: 5 })

    expect(wrapper.find('[data-test="streak-badge"]').text()).toBe('3 zile')
  })

  it('shows nothing for a guest: the badges below already ask them to sign in', () => {
    expect(mountStreak(null).find('[data-test="game-streak"]').exists()).toBe(false)
  })

  it('shows nothing while the streaks load', () => {
    expect(mountStreak(undefined).find('[data-test="game-streak"]').exists()).toBe(false)
  })
})
