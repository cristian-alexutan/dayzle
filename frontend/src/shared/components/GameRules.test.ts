import { describe, expect, it } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import { GAME_KEYS, GAME_RULES } from '../games'
import GameRules from './GameRules.vue'

describe('GameRules', () => {
  it.each(GAME_KEYS)('shows every rule of %s, translated, under its headings', (game) => {
    const wrapper = mountWithPlugins(GameRules, { props: { game } })

    const count = GAME_RULES[game].reduce((sum, section) => sum + section.rules.length, 0)
    expect(wrapper.findAll('li')).toHaveLength(count)
    // A missing translation shows its key, e.g. `rules.word.guess`.
    expect(wrapper.text()).not.toMatch(/rules\.|common\./)
    expect(wrapper.text()).not.toMatch(/\{\w+\}/)
    expect(wrapper.text()).toContain('Reguli')
    expect(wrapper.text()).toContain('Punctaj')
  })

  it('fills in the numbers, e.g. the cost of a hint', () => {
    const wrapper = mountWithPlugins(GameRules, { props: { game: 'geo' } })

    expect(wrapper.text()).toContain('300')
    expect(wrapper.text()).toContain('5000')
  })
})
