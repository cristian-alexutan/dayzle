// Routes of the GeoGuesser feature.
import type { RouteRecordRaw } from 'vue-router'

export const geoRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/geo.
    path: '/games/geo/play',
    name: 'geo',
    component: () => import('./views/GeoGameView.vue'),
  },
  {
    // A past puzzle from the archive, e.g. /games/geo/archive/2026-11-07.
    path: '/games/geo/archive/:day(\\d{4}-\\d{2}-\\d{2})',
    name: 'geo-archive',
    component: () => import('./views/GeoGameView.vue'),
  },
  {
    path: '/games/geo/practice',
    name: 'geo-practice',
    component: () => import('./views/GeoGameView.vue'),
    props: { practice: true },
  },
]
