// Routes of the Social (friends) feature.
import type { RouteRecordRaw } from 'vue-router'

export const socialRoutes: RouteRecordRaw[] = [
  {
    path: '/friends',
    name: 'friends',
    component: () => import('./views/FriendsView.vue'),
  },
]
