// Routes of the Trivia feature.
import type { RouteRecordRaw } from 'vue-router'

export const triviaRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/trivia.
    path: '/games/trivia/play',
    name: 'trivia',
    component: () => import('./views/TriviaGameView.vue'),
  },
  {
    // A past puzzle from the archive, e.g. /games/trivia/archive/2026-11-07.
    path: '/games/trivia/archive/:day(\\d{4}-\\d{2}-\\d{2})',
    name: 'trivia-archive',
    component: () => import('./views/TriviaGameView.vue'),
  },
  {
    path: '/games/trivia/practice',
    name: 'trivia-practice',
    component: () => import('./views/TriviaGameView.vue'),
    props: { practice: true },
  },
]
