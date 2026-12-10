<!--
  GeoMap: a Google map of the region. While guessing, a click puts the player's pin. With
  `results`, it shows the guessed rounds instead: the pin, the real spot and a line between.
  `missed` adds the real spot of each round left unguessed (the player gave up).
  One map serves every round of a game, so Google is loaded once rather than for each reveal.
-->
<script setup lang="ts">
import { ref, watch } from 'vue'

import {
  onThemeChange,
  pinOptions,
  themeColor,
  useRegionMap,
  type RegionMap,
} from '../composables/useRegionMap'
import type { Bounds, HintCircle, MissedRound, Point, RoundResult } from '../types'
import MapsStatusOverlay from './MapsStatusOverlay.vue'
import './map.css'

const props = withDefaults(
  defineProps<{
    bounds: Bounds
    pin?: Point | null
    /** Guessed rounds to show; while there are any, clicks don't place a pin. */
    results?: RoundResult[]
    /** Rounds left unguessed: only their real spot is shown. */
    missed?: MissedRound[]
    /** Write the round number on each real spot, for a map with several rounds. */
    numbered?: boolean
    disabled?: boolean
    /** The round's hint: the spot is somewhere in this circle. */
    hint?: HintCircle | null
  }>(),
  { pin: null, results: () => [], missed: () => [], numbered: false, disabled: false, hint: null },
)

/** Whether the map shows rounds (guessed or missed) rather than taking a guess. */
const showsRounds = () => props.results.length > 0 || props.missed.length > 0
const emit = defineEmits<{ place: [point: Point] }>()

/** Room around the pins, in pixels, when the map zooms to the guessed rounds. */
const FIT_PADDING = 48
/** Two pins a few metres apart shouldn't zoom in further than street level. */
const MAX_ZOOM = 16

const container = ref<HTMLElement | null>(null)
const { status, instance } = useRegionMap(container, () => props.bounds)

let frame: google.maps.Rectangle | null = null
let marker: google.maps.Marker | null = null
let hintCircle: google.maps.Circle | null = null
let shapes: Array<{ setMap(map: null): void }> = []

function drawFrame(kit: RegionMap) {
  frame?.setMap(null)
  frame = new kit.Rectangle({
    map: kit.map,
    bounds: props.bounds,
    clickable: false,
    fillOpacity: 0,
    strokeColor: themeColor('--dz-primary-strong'),
    strokeWeight: 2,
  })
}

function drawPin() {
  const kit = instance.value
  if (!kit) return
  marker?.setMap(null)
  marker = props.pin ? new kit.Marker(pinOptions(kit, 'guess', props.pin)) : null
}

/** Draw the hint circle and zoom to it; it lets clicks through, so a pin can go inside it. */
function drawHint({ fit }: { fit: boolean }) {
  const kit = instance.value
  if (!kit) return
  hintCircle?.setMap(null)
  hintCircle = null
  if (!props.hint) return
  hintCircle = new kit.Circle({
    map: kit.map,
    center: props.hint.center,
    radius: props.hint.radius_m,
    clickable: false,
    strokeColor: themeColor('--dz-primary-strong'),
    strokeWeight: 2,
    fillColor: themeColor('--dz-primary'),
    fillOpacity: 0.2,
  })
  const area = hintCircle.getBounds()
  if (fit && area) kit.map.fitBounds(area, FIT_PADDING)
}

/** Draw the guessed rounds and zoom to them, or zoom back out to the region when there are none. */
function drawResults({ fit }: { fit: boolean }) {
  const kit = instance.value
  if (!kit) return
  shapes.forEach((shape) => shape.setMap(null))
  shapes = []
  if (!showsRounds()) {
    if (fit) kit.map.fitBounds(props.bounds, 0)
    return
  }

  const view = new kit.LatLngBounds()
  for (const missed of props.missed) {
    view.extend(missed.location)
    shapes.push(
      new kit.Marker(
        pinOptions(kit, 'location', missed.location, props.numbered ? missed.round : undefined),
      ),
    )
  }
  for (const result of props.results) {
    view.extend(result.guess)
    view.extend(result.location)
    shapes.push(
      new kit.Polyline({
        map: kit.map,
        path: [result.guess, result.location],
        clickable: false,
        // A dashed line: Google draws dashes as repeated symbols on an invisible line.
        strokeOpacity: 0,
        icons: [
          {
            icon: {
              path: 'M 0,-1 0,1',
              strokeOpacity: 1,
              strokeColor: themeColor('--dz-text-muted'),
              scale: 2,
            },
            offset: '0',
            repeat: '10px',
          },
        ],
      }),
      new kit.Marker(pinOptions(kit, 'guess', result.guess)),
      new kit.Marker(
        pinOptions(kit, 'location', result.location, props.numbered ? result.round : undefined),
      ),
    )
  }
  if (!fit) return
  kit.map.fitBounds(view, FIT_PADDING)
  const zoomed = kit.map.addListener('idle', () => {
    zoomed.remove()
    if ((kit.map.getZoom() ?? 0) > MAX_ZOOM) kit.map.setZoom(MAX_ZOOM)
  })
}

watch(instance, (kit) => {
  if (!kit) return
  drawFrame(kit)
  kit.map.addListener('click', (event: google.maps.MapMouseEvent) => {
    if (props.disabled || showsRounds() || !event.latLng) return
    emit('place', { lat: event.latLng.lat(), lng: event.latLng.lng() })
  })
  drawPin()
  // A map made for the end screen starts on its rounds; a guess map starts on the region, or
  // on the hint's circle.
  if (showsRounds()) drawResults({ fit: true })
  else drawHint({ fit: true })
})

watch(() => props.pin, drawPin)
watch(
  () => props.hint,
  () => drawHint({ fit: true }),
)
watch(
  () => [props.results, props.missed],
  () => drawResults({ fit: true }),
  { deep: true },
)

onThemeChange(() => {
  const kit = instance.value
  if (!kit) return
  drawFrame(kit)
  drawPin()
  drawHint({ fit: false })
  drawResults({ fit: false })
})
</script>

<template>
  <div class="geo-frame" role="region">
    <div ref="container" class="geo-frame__view" data-test="map" />
    <MapsStatusOverlay :status="status" />
  </div>
</template>
