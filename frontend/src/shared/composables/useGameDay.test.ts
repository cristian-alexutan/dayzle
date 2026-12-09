import { describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useGameDay } from './useGameDay'

function dayIn(path: string | null) {
  let day = ''
  const Probe = defineComponent({
    setup() {
      day = useGameDay()
      return () => h('div')
    },
  })
  if (path === null) {
    mount(Probe)
    return day
  }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/games/word', component: Probe },
      { path: '/games/word/archive/:day', component: Probe },
    ],
  })
  return router.push(path).then(() => {
    mount(Probe, { global: { plugins: [router] } })
    return day
  })
}

describe('useGameDay', () => {
  it("is today on a game's own page", async () => {
    expect(await dayIn('/games/word')).toBe('today')
  })

  it('is the date in an archive route', async () => {
    expect(await dayIn('/games/word/archive/2026-11-07')).toBe('2026-11-07')
  })

  it('is today without a router', () => {
    expect(dayIn(null)).toBe('today')
  })
})
