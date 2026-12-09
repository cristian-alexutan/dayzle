import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useThemeStore } from '@/shared/stores/theme'
import { mountWithPlugins } from '@/tests/utils'

import GeoMap from '../components/GeoMap.vue'
import StreetViewPanorama from '../components/StreetViewPanorama.vue'
import { finishedGame, cluj, afterFirstGuess } from './fixtures'
import {
  CONTROL_POSITION,
  fake,
  installFakeGoogleMaps,
  shapesOnMap,
  uninstallFakeGoogleMaps,
  type FakeShape,
} from './fakeGoogleMaps'

beforeEach(installFakeGoogleMaps)
afterEach(uninstallFakeGoogleMaps)

describe('StreetViewPanorama', () => {
  it('shows the round without the address or street names', async () => {
    const wrapper = mountWithPlugins(StreetViewPanorama, { props: { panoramaId: 'pano-1' } })
    await flushPromises()

    const panorama = fake.panoramas[0]!
    expect(panorama.options).toMatchObject({
      pano: 'pano-1',
      addressControl: false,
      showRoadLabels: false,
    })
    expect(wrapper.find('[data-test="maps-unavailable"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('moves to the next panorama facing north', async () => {
    const wrapper = mountWithPlugins(StreetViewPanorama, { props: { panoramaId: 'pano-1' } })
    await flushPromises()

    await wrapper.setProps({ panoramaId: 'pano-2' })

    const panorama = fake.panoramas[0]!
    expect(panorama.setPano).toHaveBeenCalledWith('pano-2')
    expect(panorama.setPov).toHaveBeenCalledWith({ heading: 0, pitch: 0 })
    wrapper.unmount()
  })

  it('puts the back to start button on the panorama as a Google control', async () => {
    const wrapper = mountWithPlugins(StreetViewPanorama, { props: { panoramaId: 'pano-1' } })
    await flushPromises()

    const button = wrapper.find('[data-test="back-to-start"]')
    expect(button.text()).toBe('Înapoi la start')
    const [control] = fake.panoramas[0]!.controls[CONTROL_POSITION.LEFT_TOP]!
    expect(control?.contains(button.element)).toBe(true)
    expect(button.isVisible()).toBe(true)
    wrapper.unmount()
  })

  it('goes back to the round’s panorama, facing north and unzoomed', async () => {
    const wrapper = mountWithPlugins(StreetViewPanorama, { props: { panoramaId: 'pano-1' } })
    await flushPromises()
    const panorama = fake.panoramas[0]!

    await wrapper.find('[data-test="back-to-start"]').trigger('click')

    expect(panorama.setPano).toHaveBeenCalledWith('pano-1')
    expect(panorama.setPov).toHaveBeenCalledWith({ heading: 0, pitch: 0 })
    expect(panorama.setZoom).toHaveBeenCalledWith(0)
    wrapper.unmount()
  })

  it('goes back to the new round’s panorama after a round change', async () => {
    const wrapper = mountWithPlugins(StreetViewPanorama, { props: { panoramaId: 'pano-1' } })
    await flushPromises()
    await wrapper.setProps({ panoramaId: 'pano-2' })
    const panorama = fake.panoramas[0]!
    panorama.setPano.mockClear()

    await wrapper.find('[data-test="back-to-start"]').trigger('click')

    expect(panorama.setPano).toHaveBeenCalledWith('pano-2')
    wrapper.unmount()
  })

  it('says so when no browser key is configured', async () => {
    vi.stubEnv('VITE_GOOGLE_MAPS_BROWSER_KEY', '')
    vi.spyOn(console, 'warn').mockImplementation(() => {})

    const wrapper = mountWithPlugins(StreetViewPanorama, { props: { panoramaId: 'pano-1' } })
    await flushPromises()

    expect(wrapper.find('[data-test="maps-unavailable"]').text()).toBe(
      'Imaginea și harta nu pot fi afișate acum.',
    )
    expect(fake.panoramas).toHaveLength(0)
    expect(wrapper.find('[data-test="back-to-start"]').isVisible()).toBe(false)
    wrapper.unmount()
  })

  it('says so when Google cannot be loaded', async () => {
    fake.importLibrary.mockRejectedValueOnce(new Error('offline'))

    const wrapper = mountWithPlugins(StreetViewPanorama, { props: { panoramaId: 'pano-1' } })
    await flushPromises()

    expect(wrapper.find('[data-test="maps-unavailable"]').exists()).toBe(true)
    wrapper.unmount()
  })
})

describe('GeoMap', () => {
  async function mountMap(props: Partial<InstanceType<typeof GeoMap>['$props']> = {}) {
    const wrapper = mountWithPlugins(GeoMap, {
      props: { bounds: cluj.bounds, pin: null, ...props },
    })
    await flushPromises()
    return wrapper
  }

  it('shows the whole region, without the Street View pegman', async () => {
    const wrapper = await mountMap()

    const map = fake.maps[0]!
    expect(map.options).toMatchObject({ streetViewControl: false, clickableIcons: false })
    expect(map.fitBounds).toHaveBeenCalledWith(cluj.bounds, 0)
    expect(shapesOnMap('rectangle')[0]!.options.bounds).toEqual(cluj.bounds)
    wrapper.unmount()
  })

  it('places the pin where the player clicks', async () => {
    const wrapper = await mountMap()

    fake.maps[0]!.click({ lat: 46.77, lng: 23.6 })

    expect(wrapper.emitted('place')).toEqual([[{ lat: 46.77, lng: 23.6 }]])
    wrapper.unmount()
  })

  it('ignores clicks while a guess is being sent', async () => {
    const wrapper = await mountMap({ disabled: true })

    fake.maps[0]!.click({ lat: 46.77, lng: 23.6 })

    expect(wrapper.emitted('place')).toBeUndefined()
    wrapper.unmount()
  })

  it('draws, moves and removes the pin', async () => {
    const wrapper = await mountMap()

    await wrapper.setProps({ pin: { lat: 46.77, lng: 23.6 } })
    expect(shapesOnMap('marker').map((marker) => marker.options.position)).toEqual([
      { lat: 46.77, lng: 23.6 },
    ])

    await wrapper.setProps({ pin: { lat: 46.78, lng: 23.61 } })
    expect(shapesOnMap('marker').map((marker) => marker.options.position)).toEqual([
      { lat: 46.78, lng: 23.61 },
    ])

    await wrapper.setProps({ pin: null })
    expect(shapesOnMap('marker')).toHaveLength(0)
    wrapper.unmount()
  })

  it('draws the hint circle, zooms to it and still lets the pin go inside it', async () => {
    const hint = { round: 1, center: { lat: 46.77, lng: 23.6 }, radius_m: 1000 }
    const wrapper = await mountMap({ hint })

    const [circle] = shapesOnMap('circle')
    expect(circle!.options).toMatchObject({ center: hint.center, radius: 1000, clickable: false })
    fake.maps[0]!.click({ lat: 46.771, lng: 23.601 })
    expect(wrapper.emitted('place')).toHaveLength(1)

    await wrapper.setProps({ hint: null })
    expect(shapesOnMap('circle')).toHaveLength(0)
    wrapper.unmount()
  })
})

describe('GeoMap with guessed rounds', () => {
  const positions = (shapes: FakeShape[]) => shapes.map((shape) => shape.options.position)

  it('shows the guess, the real spot and a line between, zoomed to them', async () => {
    const result = afterFirstGuess.results[0]!
    const wrapper = mountWithPlugins(GeoMap, {
      props: { bounds: cluj.bounds, results: [result] },
    })
    await flushPromises()

    expect(positions(shapesOnMap('marker'))).toEqual([result.guess, result.location])
    expect(shapesOnMap('polyline')[0]!.options.path).toEqual([result.guess, result.location])
    const map = fake.maps[0]!
    expect(map.fitBounds).toHaveBeenLastCalledWith(
      expect.objectContaining({ points: [result.guess, result.location] }),
      48,
    )
    wrapper.unmount()
  })

  it('does not zoom closer than street level for a very close guess', async () => {
    const wrapper = mountWithPlugins(GeoMap, {
      props: { bounds: cluj.bounds, results: afterFirstGuess.results },
    })
    await flushPromises()
    const map = fake.maps[0]!
    map.zoom = 20

    map.trigger('idle')

    expect(map.setZoom).toHaveBeenCalledWith(16)
    wrapper.unmount()
  })

  it('numbers the real spots on the end map', async () => {
    const wrapper = mountWithPlugins(GeoMap, {
      props: { bounds: cluj.bounds, results: finishedGame.results, numbered: true },
    })
    await flushPromises()

    const labels = shapesOnMap('marker')
      .map((marker) => (marker.options.label as { text: string } | undefined)?.text)
      .filter(Boolean)
    expect(labels).toEqual(['1', '2', '3', '4', '5'])
    expect(shapesOnMap('polyline')).toHaveLength(5)
    wrapper.unmount()
  })

  it('shows the numbered real spots of rounds missed by giving up, and takes no click', async () => {
    const missed = [1, 2].map((round) => ({
      round,
      location: { lat: 46.8, lng: 23.55 + round / 100 },
    }))
    const wrapper = mountWithPlugins(GeoMap, {
      props: { bounds: cluj.bounds, missed, numbered: true },
    })
    await flushPromises()

    const labels = shapesOnMap('marker').map(
      (marker) => (marker.options.label as { text: string } | undefined)?.text,
    )
    expect(labels).toEqual(['1', '2'])
    expect(shapesOnMap('polyline')).toHaveLength(0)
    expect(fake.maps[0]!.fitBounds).toHaveBeenLastCalledWith(
      expect.objectContaining({ points: [missed[0]!.location, missed[1]!.location] }),
      48,
    )
    fake.maps[0]!.click({ lat: 46.77, lng: 23.6 })
    expect(wrapper.emitted('place')).toBeUndefined()
    wrapper.unmount()
  })

  it('reuses one map: reveals a round, then goes back to the region with no clicks lost', async () => {
    const result = afterFirstGuess.results[0]!
    const wrapper = mountWithPlugins(GeoMap, { props: { bounds: cluj.bounds, pin: null } })
    await flushPromises()
    const map = fake.maps[0]!

    await wrapper.setProps({ results: [result] })
    expect(shapesOnMap('polyline')).toHaveLength(1)
    map.click({ lat: 46.77, lng: 23.6 })
    expect(wrapper.emitted('place')).toBeUndefined()

    await wrapper.setProps({ results: [] })
    expect(shapesOnMap('polyline')).toHaveLength(0)
    expect(shapesOnMap('marker')).toHaveLength(0)
    expect(map.fitBounds).toHaveBeenLastCalledWith(cluj.bounds, 0)
    map.click({ lat: 46.77, lng: 23.6 })
    expect(wrapper.emitted('place')).toEqual([[{ lat: 46.77, lng: 23.6 }]])
    expect(fake.maps).toHaveLength(1)
    wrapper.unmount()
  })

  it('redraws pins, lines and the frame in the new colors when the theme changes', async () => {
    const wrapper = mountWithPlugins(GeoMap, {
      props: { bounds: cluj.bounds, pin: null, results: afterFirstGuess.results },
    })
    await flushPromises()
    const before = new Set(shapesOnMap('marker'))
    const theme = useThemeStore()

    theme.mode = theme.isDark ? 'light' : 'dark'
    await flushPromises()

    expect(shapesOnMap('marker')).toHaveLength(2)
    expect(shapesOnMap('marker').some((marker) => before.has(marker))).toBe(false)
    expect(shapesOnMap('rectangle')).toHaveLength(1)
    expect(shapesOnMap('polyline')).toHaveLength(1)
    wrapper.unmount()
  })
})
