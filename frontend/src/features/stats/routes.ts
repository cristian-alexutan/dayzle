// Routes of the Stats (profile, streaks, badges) feature.
import type { RouteRecordRaw } from 'vue-router'

export const statsRoutes: RouteRecordRaw[] = [
  {
    path: '/profile',
    name: 'profile',
    component: () => import('./views/ProfileView.vue'),
  },
]
