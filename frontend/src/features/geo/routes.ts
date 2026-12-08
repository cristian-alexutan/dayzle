// Routes of the GeoGuesser feature.
import type { RouteRecordRaw } from 'vue-router'

export const geoRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/geo.
    path: '/games/geo/play',
    name: 'geo',
    component: () => import('./views/GeoGameView.vue'),
  },
]
