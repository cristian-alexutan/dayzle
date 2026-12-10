import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import EarnedBadges from './EarnedBadges.vue'

const router = createRouter({ history: createMemoryHistory(), routes: [] })

function mountBadges(props: InstanceType<typeof EarnedBadges>['$props']) {
  return mountWithPlugins(EarnedBadges, { props, global: { plugins: [router] } })
}

describe('EarnedBadges', () => {
  it('shows nothing when the game earned no badge', () => {
    const wrapper = mountBadges({ badges: [] })

    expect(wrapper.find('[data-test="earned-badges"]').exists()).toBe(false)
  })

  it('lists the earned badges and the level of one with levels', () => {
    const wrapper = mountBadges({
      badges: [
        { key: 'first_try', level: 1, levels: [] },
        { key: 'streak', level: 2, levels: [7, 30, 100] },
      ],
    })

    expect(wrapper.find('[data-test="earned-first_try"]').text()).toBe('Din prima')
    expect(wrapper.find('[data-test="earned-streak"]').text()).toContain('Nivelul 2')
  })

  it('invites a guest to sign in', () => {
    const wrapper = mountBadges({ badges: [], signedOut: true })

    expect(wrapper.find('[data-test="badges-sign-in"]').exists()).toBe(true)
  })
})
