import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import { useGameDateLabel } from './useGameDateLabel'

function labelFor(practice: boolean, path = '/games/word/play') {
  const Probe = defineComponent({
    setup() {
      const label = useGameDateLabel(practice)
      return () => h('p', label.value)
    },
  })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/games/word/play', component: Probe },
      { path: '/games/word/archive/:day', component: Probe },
    ],
  })
  return { Probe, router, path }
}

async function render(practice: boolean, path?: string) {
  const { Probe, router, path: target } = labelFor(practice, path)
  await router.push(target)
  await router.isReady()
  return mountWithPlugins(Probe, { global: { plugins: [router] } }).text()
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-11T10:00:00Z'))
})

afterEach(() => {
  vi.useRealTimers()
})

describe('useGameDateLabel', () => {
  it("shows today's date in Romania", async () => {
    expect(await render(false)).toBe('Vineri, 11 decembrie')
  })

  it('shows the archive day being played, with its year', async () => {
    expect(await render(false, '/games/word/archive/2026-11-07')).toBe('Sâmbătă, 7 noiembrie 2026')
  })

  it('is empty for a practice round, whose title already says so', async () => {
    expect(await render(true)).toBe('')
  })
})
