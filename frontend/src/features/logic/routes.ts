// Routes of the Logic feature.
import type { RouteRecordRaw } from 'vue-router'

export const logicRoutes: RouteRecordRaw[] = [
  {
    // The game's landing page (rules, Start, Practice) is at /games/logic.
    path: '/games/logic/play',
    name: 'logic',
    component: () => import('./views/LogicGameView.vue'),
  },
  {
    // A past puzzle from the archive, e.g. /games/logic/archive/2026-11-07.
    path: '/games/logic/archive/:day(\\d{4}-\\d{2}-\\d{2})',
    name: 'logic-archive',
    component: () => import('./views/LogicGameView.vue'),
  },
  {
    path: '/games/logic/practice',
    name: 'logic-practice',
    component: () => import('./views/LogicGameView.vue'),
    props: { practice: true },
  },
]
