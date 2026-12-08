import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import SubscriptionPanel from '../components/SubscriptionPanel.vue'

const fetchMock = vi.fn()

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

const inactive = { is_subscriber: false, tier: 'user', has_archive_access: false }
const active = { is_subscriber: true, tier: 'subscriber', has_archive_access: true }

async function mountPanel(status: unknown) {
  fetchMock.mockResolvedValueOnce(jsonResponse(200, status))
  const wrapper = mountWithPlugins(SubscriptionPanel)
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

describe('SubscriptionPanel', () => {
  it('lets a user activate the subscription', async () => {
    const wrapper = await mountPanel(inactive)
    expect(wrapper.find('[data-test="subscription-toggle"]').text()).toBe('Abonează-te')
    fetchMock.mockResolvedValueOnce(jsonResponse(200, active))

    await wrapper.find('[data-test="subscription-toggle"]').trigger('click')
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toContain('/subscriptions/activate/')
    expect(wrapper.find('[data-test="subscription-toggle"]').text()).toBe('Anulează abonamentul')
    expect(wrapper.emitted('changed')).toHaveLength(1)
  })

  it('lets a subscriber cancel it', async () => {
    const wrapper = await mountPanel(active)
    fetchMock.mockResolvedValueOnce(jsonResponse(200, inactive))

    await wrapper.find('[data-test="subscription-toggle"]').trigger('click')
    await flushPromises()

    expect(fetchMock.mock.calls[1]![0]).toContain('/subscriptions/cancel/')
    expect(wrapper.find('[data-test="subscription-toggle"]').text()).toBe('Abonează-te')
  })

  it('has no button for an admin, who needs no subscription', async () => {
    const wrapper = await mountPanel({
      is_subscriber: false,
      tier: 'admin',
      has_archive_access: true,
    })

    expect(wrapper.find('[data-test="subscription-toggle"]').exists()).toBe(false)
  })
})
