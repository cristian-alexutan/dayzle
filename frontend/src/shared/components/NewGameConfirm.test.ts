import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import NewGameConfirm from './NewGameConfirm.vue'

afterEach(() => {
  document.body.innerHTML = ''
})

const inBody = (test: string) => document.body.querySelector<HTMLElement>(`[data-test="${test}"]`)

async function mountOpen() {
  const wrapper = mountWithPlugins(NewGameConfirm, {
    props: { visible: true },
    attachTo: document.body,
  })
  await flushPromises()
  return wrapper
}

describe('NewGameConfirm', () => {
  it('confirms only from the dialog', async () => {
    const wrapper = await mountOpen()
    expect(inBody('new-game-dialog')!.textContent).toContain('se pierde')

    inBody('new-game-confirm')!.click()
    await flushPromises()
    expect(wrapper.emitted('confirm')).toEqual([[]])
    expect(wrapper.emitted('update:visible')).toEqual([[false]])
    wrapper.unmount()
  })

  it('closes without a new game when the player keeps playing', async () => {
    const wrapper = await mountOpen()

    inBody('new-game-cancel')!.click()
    await flushPromises()
    expect(wrapper.emitted('confirm')).toBeUndefined()
    expect(wrapper.emitted('update:visible')).toEqual([[false]])
    wrapper.unmount()
  })
})
