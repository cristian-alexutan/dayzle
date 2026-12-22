import { flushPromises } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { mountWithPlugins } from '@/tests/utils'

import LockedPage from './LockedPage.vue'

function mountLocked(props: { variant: 'signIn' | 'subscribe'; message?: string }) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/login', component: { template: '<div />' } },
      { path: '/profile', component: { template: '<div />' } },
    ],
  })
  return { router, wrapper: mountWithPlugins(LockedPage, { props, global: { plugins: [router] } }) }
}

describe('LockedPage', () => {
  it('asks a guest to sign in, and the button goes to the login page', async () => {
    const { wrapper, router } = mountLocked({ variant: 'signIn' })
    await router.push('/')

    expect(wrapper.find('[data-test="locked-message"]').text()).toBe(
      'Autentifică-te ca să vezi asta',
    )
    await wrapper.find('[data-test="locked-button"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/login')
    expect(router.currentRoute.value.query.next).toBe('/')
  })

  it("tells a user the archive is for subscribers, and the button opens the profile's subscription", async () => {
    const { wrapper, router } = mountLocked({ variant: 'subscribe' })
    await router.push('/')

    expect(wrapper.find('[data-test="locked-message"]').text()).toBe('Arhiva este pentru abonați')
    await wrapper.find('[data-test="locked-button"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/profile?section=subscription')
  })

  it('shows a custom message instead of the default one', () => {
    const { wrapper } = mountLocked({ variant: 'signIn', message: 'Sign in to see your stats' })

    expect(wrapper.find('[data-test="locked-message"]').text()).toBe('Sign in to see your stats')
  })
})
