// Routes of the Math feature.
import type { RouteRecordRaw } from 'vue-router'

export const mathRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/math.
    path: '/games/math/play',
    name: 'math',
    component: () => import('./views/MathGameView.vue'),
  },
  {
    // A past puzzle from the archive, e.g. /games/math/archive/2026-11-07.
    path: '/games/math/archive/:day(\\d{4}-\\d{2}-\\d{2})',
    name: 'math-archive',
    component: () => import('./views/MathGameView.vue'),
  },
  {
    path: '/games/math/practice',
    name: 'math-practice',
    component: () => import('./views/MathGameView.vue'),
    props: { practice: true },
  },
]
