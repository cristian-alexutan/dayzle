import { describe, expect, it, vi } from 'vitest'

import { useConfirmedRestart } from './useConfirmedRestart'

describe('useConfirmedRestart', () => {
  it('starts at once when nothing would be lost', () => {
    const start = vi.fn()
    const restart = useConfirmedRestart(() => false, start)

    restart.request('cluj')

    expect(start).toHaveBeenCalledWith('cluj')
    expect(restart.visible.value).toBe(false)
  })

  it('asks first, then starts with what was requested', () => {
    const start = vi.fn()
    const restart = useConfirmedRestart(() => true, start)

    restart.request('zalau')
    expect(start).not.toHaveBeenCalled()
    expect(restart.visible.value).toBe(true)

    restart.confirm()
    expect(start).toHaveBeenCalledWith('zalau')
    expect(restart.visible.value).toBe(false)
  })
})
