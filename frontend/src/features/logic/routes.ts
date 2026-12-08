// Routes of the Logic feature.
import type { RouteRecordRaw } from 'vue-router'

export const logicRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/logic.
    path: '/games/logic/play',
    name: 'logic',
    component: () => import('./views/LogicGameView.vue'),
  },
]
