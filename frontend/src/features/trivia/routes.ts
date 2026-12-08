// Routes of the Trivia feature.
import type { RouteRecordRaw } from 'vue-router'

export const triviaRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/trivia.
    path: '/games/trivia/play',
    name: 'trivia',
    component: () => import('./views/TriviaGameView.vue'),
  },
]
