import { describe, expect, it } from 'vitest'

import { initials } from './initials'

describe('initials', () => {
  it('takes the first letters of the first two words', () => {
    expect(initials('Ana Maria Popescu')).toBe('AM')
  })

  it('takes the first two letters of a single word', () => {
    expect(initials('  ana ')).toBe('AN')
  })

  it('is empty for an empty name', () => {
    expect(initials('')).toBe('')
  })
})
