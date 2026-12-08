import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import HowToPlay from './HowToPlay.vue'

afterEach(() => {
  document.body.innerHTML = ''
})

describe('HowToPlay', () => {
  it("opens the game's rules from the ? button and closes them", async () => {
    const wrapper = mountWithPlugins(HowToPlay, {
      props: { game: 'word' },
      attachTo: document.body,
    })
    await flushPromises()
    expect(wrapper.emitted('update:visible')).toBeUndefined()
    expect(document.body.querySelector('[data-test="how-to-play-rules"]')).toBeNull()

    await wrapper.find('[data-test="how-to-play"]').trigger('click')
    await flushPromises()

    const dialog = document.body.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain('Cum se joacă')
    expect(dialog.querySelector('[data-test="rules-word"]')).not.toBeNull()
    expect(dialog.textContent).toContain('Fiecare indiciu costă 2 puncte.')

    document.body.querySelector<HTMLElement>('[data-test="how-to-play-close"]')!.click()
    await flushPromises()
    expect(wrapper.emitted('update:visible')).toEqual([[true], [false]])
    wrapper.unmount()
  })
})
