import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import GiveUpButton from './GiveUpButton.vue'

afterEach(() => {
  document.body.innerHTML = ''
})

const inBody = (test: string) =>
  document.body.querySelector<HTMLElement>(`[data-test="${test}"]`)

async function openDialog() {
  const wrapper = mountWithPlugins(GiveUpButton, { attachTo: document.body })
  await wrapper.find('[data-test="give-up"]').trigger('click')
  await flushPromises()
  return wrapper
}

describe('GiveUpButton', () => {
  it('asks before giving up, and confirms only from the dialog', async () => {
    const wrapper = await openDialog()
    expect(wrapper.emitted('confirm')).toBeUndefined()
    expect(inBody('give-up-dialog')!.textContent).toContain('vezi soluția')

    inBody('give-up-confirm')!.click()
    await flushPromises()
    expect(wrapper.emitted('confirm')).toEqual([[]])
    expect(wrapper.emitted('update:visible')).toEqual([[true], [false]])
    wrapper.unmount()
  })

  it('closes without giving up when the player keeps playing', async () => {
    const wrapper = await openDialog()

    inBody('give-up-cancel')!.click()
    await flushPromises()
    expect(wrapper.emitted('confirm')).toBeUndefined()
    expect(wrapper.emitted('update:visible')).toEqual([[true], [false]])
    wrapper.unmount()
  })
})
