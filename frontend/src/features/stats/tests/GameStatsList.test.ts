import { describe, expect, it } from 'vitest'

import { makeGameStats } from '@/tests/streaks'
import { mountWithPlugins } from '@/tests/utils'

import GameStatsList from '../components/GameStatsList.vue'
import type { GameKey } from '../types'

function rows(game: GameKey) {
  const wrapper = mountWithPlugins(GameStatsList, { props: { game, stats: makeGameStats() } })
  return wrapper
    .findAll('.game-stats-list__row')
    .map((row) => [row.find('dt').text(), row.find('dd').text()])
}

describe('GameStatsList', () => {
  it("shows Word's games played, win rate and average attempts", () => {
    expect(rows('word')).toEqual([
      ['Jocuri jucate', '4'],
      ['Rată de câștig', '75%'],
      ['Încercări în medie', '3,7'],
    ])
  })

  it("shows Logic's solve times as minutes and seconds", () => {
    expect(rows('logic')).toEqual([
      ['Jocuri jucate', '2'],
      ['Timp mediu', '1:35'],
      ['Cel mai bun timp', '1:01'],
    ])
  })

  it("shows Trivia's average out of 5 and perfect quizzes", () => {
    expect(rows('trivia')).toEqual([
      ['Jocuri jucate', '3'],
      ['Scor mediu', '3,5/5'],
      ['Chestionare perfecte', '1'],
    ])
  })

  it("shows Grupuri's win rate and games without a mistake", () => {
    expect(rows('groups')).toEqual([
      ['Jocuri jucate', '5'],
      ['Rată de câștig', '60%'],
      ['Jocuri fără greșeli', '2'],
    ])
  })

  it('shows a dash for what a game never played has nothing to average', () => {
    expect(rows('geo')).toEqual([
      ['Jocuri jucate', '0'],
      ['Scor total mediu', '—'],
      ['Cel mai bun total', '—'],
    ])
    expect(rows('math')).toEqual([
      ['Jocuri jucate', '0'],
      ['Scor mediu', '—'],
      ['Rezolvări exacte', '0'],
    ])
  })
})
