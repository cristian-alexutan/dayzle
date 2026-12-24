import { describe, expect, it } from 'vitest'

import { dailyResult, type DailyStatus } from './dailyStatus'

function day(fields: Partial<DailyStatus>): DailyStatus {
  return {
    status: 'completed',
    solved: true,
    given_up: false,
    score: null,
    duration_ms: 60_000,
    guesses: null,
    next_puzzle_at: '2026-12-24T00:00:00+02:00',
    ...fields,
  } as DailyStatus
}

describe('dailyResult', () => {
  it("tells Cuvântăl's tries, and none when it wasn't solved", () => {
    expect(dailyResult('word', day({ guesses: 3 }))).toEqual({
      outcome: 'solved',
      tries: 3,
      maxTries: 6,
      score: null,
      max: null,
    })
    expect(dailyResult('word', day({ solved: false, guesses: 6 })).tries).toBeNull()
  })

  it('tells Printre cuvinte by its tries, out of 10', () => {
    expect(dailyResult('between', day({ guesses: 7, score: 4 }))).toMatchObject({
      tries: 7,
      maxTries: 10,
      score: null,
    })
  })

  it("counts Trivia's half points as questions, out of 5", () => {
    expect(dailyResult('trivia', day({ score: 7 }))).toMatchObject({ score: 3.5, max: 5 })
  })

  it('gives the maximum only to the games that have one', () => {
    expect(dailyResult('math', day({ score: 850 }))).toMatchObject({ score: 850, max: 1000 })
    expect(dailyResult('geo', day({ score: 4200 }))).toMatchObject({ score: 4200, max: 5000 })
    expect(dailyResult('logic', day({ score: 900 }))).toMatchObject({ score: 900, max: null })
  })

  it('puts giving up before solved', () => {
    expect(dailyResult('logic', day({ given_up: true, solved: false })).outcome).toBe('gaveUp')
  })
})
