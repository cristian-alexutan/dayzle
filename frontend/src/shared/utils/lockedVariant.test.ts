import { describe, expect, it } from 'vitest'

import { lockedVariantFor } from './lockedVariant'

describe('lockedVariantFor', () => {
  it('asks a guest to sign in and a user to subscribe', () => {
    expect(lockedVariantFor('authentication_required')).toBe('signIn')
    expect(lockedVariantFor('insufficient_tier')).toBe('subscribe')
  })

  it('is null for every other error', () => {
    expect(lockedVariantFor('no_puzzle')).toBeNull()
    expect(lockedVariantFor(null)).toBeNull()
  })
})
