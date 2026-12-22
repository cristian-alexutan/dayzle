import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import BadgeGrid from '../components/BadgeGrid.vue'

const fetchMock = vi.fn()

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

const router = createRouter({ history: createMemoryHistory(), routes: [] })

async function mountGrid(response: Response) {
  fetchMock.mockResolvedValueOnce(response)
  const wrapper = mountWithPlugins(BadgeGrid, { global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  localStorage.clear()
  fetchMock.mockReset()
  vi.unstubAllGlobals()
})

describe('BadgeGrid', () => {
  it('shows the level of earned badges and grays out the others with their rule', async () => {
    const wrapper = await mountGrid(
      jsonResponse(200, [
        {
          key: 'streak',
          name: 'Streak',
          rule: '',
          levels: [7, 30, 100],
          earned: true,
          level: 2,
          awarded_at: '2026-11-07T10:00:00Z',
        },
        {
          key: 'bullseye',
          name: 'Bullseye',
          rule: '',
          levels: [],
          earned: false,
          level: 0,
          awarded_at: null,
        },
      ]),
    )

    const streak = wrapper.find('[data-test="badge-streak"]')
    expect(streak.attributes('data-earned')).toBe('true')
    expect(streak.find('[data-test="badge-level"]').text()).toBe('Nivelul 2')
    // Every badge says what it is for, earned or not.
    expect(streak.find('[data-test="badge-rule"]').text()).toBe(
      'Termină un joc zilnic 7, 30 și 100 de zile la rând',
    )

    const bullseye = wrapper.find('[data-test="badge-bullseye"]')
    expect(bullseye.attributes('data-earned')).toBe('false')
    expect(bullseye.classes()).toContain('badge--locked')
    expect(bullseye.text()).toContain('Neobținută')
    expect(bullseye.find('[data-test="badge-rule"]').text()).toBe(
      'Obține 1000 de puncte într-o rundă RoGuesser',
    )
  })

  it('shows the sign-in message to a guest', async () => {
    const wrapper = await mountGrid(
      jsonResponse(401, { error: { code: 'authentication_required', message: '', details: null } }),
    )

    expect(wrapper.find('[data-test="locked-signIn"]').exists()).toBe(true)
  })
})
