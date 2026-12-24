import {
  createRouter,
  createWebHistory,
  type Router,
  type RouterHistory,
  type RouteRecordRaw,
} from 'vue-router'

import {
  authRoutes,
  registerAuthGuards,
  sessionKey,
  type SessionReader,
  type SessionState,
} from '@/features/auth'
import { archiveRoutes } from '@/features/archive'
import { betweenRoutes } from '@/features/between'
import { geoRoutes } from '@/features/geo'
import { leaderboardRoutes } from '@/features/leaderboards'
import { logicRoutes } from '@/features/logic'
import { mathRoutes } from '@/features/math'
import { socialRoutes } from '@/features/social'
import { triviaRoutes } from '@/features/trivia'
import { wordRoutes } from '@/features/word'
import { GAME_KEYS } from '@/shared/games'

import { appQueryClient } from '../queryClient'

export const appRoutes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: () => import('../views/HomeView.vue'),
  },
  {
    path: '/profile',
    name: 'profile',
    component: () => import('../views/ProfileView.vue'),
  },
  ...authRoutes,
  ...socialRoutes,
  ...archiveRoutes,
  {
    // A game's landing page: its rules, Start and Practice. The game itself is at .../play.
    path: `/games/:game(${GAME_KEYS.join('|')})`,
    name: 'game-landing',
    component: () => import('../views/GameLandingView.vue'),
    props: true,
  },
  ...wordRoutes,
  ...mathRoutes,
  ...logicRoutes,
  ...triviaRoutes,
  ...geoRoutes,
  ...betweenRoutes,
  ...leaderboardRoutes,
]

export function createAppRouter(
  history: RouterHistory = createWebHistory(import.meta.env.BASE_URL),
  getSession: SessionReader = () => appQueryClient.getQueryData<SessionState>(sessionKey),
  extraRoutes: RouteRecordRaw[] = [],
): Router {
  const routerInstance = createRouter({
    history,
    routes: [...appRoutes, ...extraRoutes],
  })
  registerAuthGuards(routerInstance, getSession)
  return routerInstance
}

const router = createAppRouter()

export default router
