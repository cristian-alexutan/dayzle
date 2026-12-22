import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import GameShell from './GameShell.vue'

describe('GameShell', () => {
  it('shows the title and the game', () => {
    const wrapper = mountWithPlugins(GameShell, {
      props: { title: 'Joc' },
      slots: { default: 'board' },
    })

    expect(wrapper.find('h1').text()).toBe('Joc')
    expect(wrapper.text()).toContain('board')
    expect(wrapper.classes()).not.toContain('game-shell--wide')
  })

  it('puts actions next to the title only when a game has some', () => {
    const withActions = mountWithPlugins(GameShell, {
      props: { title: 'Joc' },
      slots: { actions: '<button class="hint">?</button>' },
    })
    const without = mountWithPlugins(GameShell, { props: { title: 'Joc' } })

    expect(withActions.find('.game-shell__actions .hint').exists()).toBe(true)
    expect(without.find('.game-shell__actions').exists()).toBe(false)
  })

  it('lets a game draw its own title', () => {
    const wrapper = mountWithPlugins(GameShell, {
      props: { title: 'Joc' },
      slots: { title: '<span class="logo">J*c</span>' },
    })

    expect(wrapper.find('h1 .logo').text()).toBe('J*c')
  })

  it('frames a game in its colors, with its sticker, the date and a link back to it', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:path(.*)*', component: { template: '<div />' } }],
    })
    const wrapper = mountWithPlugins(GameShell, {
      props: { title: 'Cuvântăl', game: 'word', subtitle: 'Vineri, 11 decembrie' },
      global: { plugins: [router] },
    })
    await router.isReady()

    expect(wrapper.classes()).toContain('dz-game--word')
    expect(wrapper.find('.game-shell__sticker .pi-th-large').exists()).toBe(true)
    expect(wrapper.find('.game-shell__subtitle').text()).toBe('Vineri, 11 decembrie')
    expect(wrapper.find('[data-test="game-back"]').attributes('href')).toBe('/games/word')
  })

  it('leaves out the back link without a router', () => {
    const wrapper = mountWithPlugins(GameShell, { props: { title: 'Joc', game: 'word' } })

    expect(wrapper.find('[data-test="game-back"]').exists()).toBe(false)
  })

  it('gives a wide game more room', () => {
    const wrapper = mountWithPlugins(GameShell, { props: { title: 'Joc', wide: true } })

    expect(wrapper.classes()).toContain('game-shell--wide')
  })
})
