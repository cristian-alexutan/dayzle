// Routes of the Leaderboards feature.
import type { RouteRecordRaw } from 'vue-router'

import { GAMES } from './types'

export const leaderboardRoutes: RouteRecordRaw[] = [
  { path: '/leaderboards', redirect: `/leaderboards/${GAMES[0]}` },
  {
    path: `/leaderboards/:game(${GAMES.join('|')})`,
    name: 'leaderboard',
    component: () => import('./views/LeaderboardView.vue'),
    props: true,
  },
]
