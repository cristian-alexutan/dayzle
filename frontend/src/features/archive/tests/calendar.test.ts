import { describe, expect, it } from 'vitest'

import { formatMonth, monthOf, monthWeeks, weekdayNames } from '../calendar'

describe('archive calendar', () => {
  it('finds the month of a day', () => {
    expect(monthOf('2026-11-07')).toBe('2026-11')
  })

  it('lays a month out in weeks from Monday to Sunday', () => {
    // 1 December 2026 is a Tuesday; 31 December a Thursday.
    const weeks = monthWeeks('2026-12')
    expect(weeks).toHaveLength(5)
    expect(weeks[0]).toEqual([
      null,
      '2026-12-01',
      '2026-12-02',
      '2026-12-03',
      '2026-12-04',
      '2026-12-05',
      '2026-12-06',
    ])
    expect(weeks[4]).toEqual([
      '2026-12-28',
      '2026-12-29',
      '2026-12-30',
      '2026-12-31',
      null,
      null,
      null,
    ])
  })

  it('names the month and the weekdays in the player’s language', () => {
    expect(formatMonth('2026-12', 'ro')).toBe('Decembrie 2026')
    expect(formatMonth('2026-12', 'en')).toBe('December 2026')
    expect(weekdayNames('en')).toEqual(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'])
  })
})
