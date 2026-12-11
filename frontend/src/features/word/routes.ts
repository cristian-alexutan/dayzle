// Routes of the Word feature.
import type { RouteRecordRaw } from 'vue-router'

export const wordRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/word.
    path: '/games/word/play',
    name: 'word',
    component: () => import('./views/WordGameView.vue'),
  },
  {
    // A past puzzle from the archive, e.g. /games/word/archive/2026-11-07.
    path: '/games/word/archive/:day(\\d{4}-\\d{2}-\\d{2})',
    name: 'word-archive',
    component: () => import('./views/WordGameView.vue'),
  },
  {
    path: '/games/word/practice',
    name: 'word-practice',
    component: () => import('./views/WordGameView.vue'),
    props: { practice: true },
  },
]
