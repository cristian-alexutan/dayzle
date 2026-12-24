// Routes of the Between feature.
import type { RouteRecordRaw } from 'vue-router'

export const betweenRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/between.
    path: '/games/between/play',
    name: 'between',
    component: () => import('./views/BetweenGameView.vue'),
  },
  {
    // A past puzzle from the archive, e.g. /games/between/archive/2026-11-07.
    path: '/games/between/archive/:day(\\d{4}-\\d{2}-\\d{2})',
    name: 'between-archive',
    component: () => import('./views/BetweenGameView.vue'),
  },
  {
    path: '/games/between/practice',
    name: 'between-practice',
    component: () => import('./views/BetweenGameView.vue'),
    props: { practice: true },
  },
]
