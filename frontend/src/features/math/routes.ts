// Routes of the Math feature.
import type { RouteRecordRaw } from 'vue-router'

export const mathRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/math.
    path: '/games/math/play',
    name: 'math',
    component: () => import('./views/MathGameView.vue'),
  },
]
