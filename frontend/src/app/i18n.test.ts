import { describe, expect, it } from 'vitest'

import { createAppI18n, romanianPlural } from './i18n'

describe('romanianPlural', () => {
  it('adds "de" from 20 up with four forms, as Romanian does', () => {
    const i18n = createAppI18n()
    i18n.global.locale.value = 'ro'
    const days = (count: number) => i18n.global.t('common.streak.days', { count }, count)

    expect(days(0)).toBe('0 zile')
    expect(days(1)).toBe('1 zi')
    expect(days(2)).toBe('2 zile')
    expect(days(19)).toBe('19 zile')
    expect(days(20)).toBe('20 de zile')
    expect(days(100)).toBe('100 de zile')
    expect(days(101)).toBe('101 zile')
    expect(days(120)).toBe('120 de zile')
  })

  it('keeps the usual forms for messages with two or three', () => {
    expect([0, 1, 2, 20].map((n) => romanianPlural(n, 2))).toEqual([1, 0, 1, 1])
    expect([0, 1, 2, 20].map((n) => romanianPlural(n, 3))).toEqual([0, 1, 2, 2])
  })
})
