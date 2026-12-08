// Routes of the Word feature.
import type { RouteRecordRaw } from 'vue-router'

export const wordRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/word.
    path: '/games/word/play',
    name: 'word',
    component: () => import('./views/WordGameView.vue'),
  },
]
