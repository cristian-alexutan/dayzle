import type { RouteRecordRaw } from 'vue-router'

export const groupsRoutes: RouteRecordRaw[] = [
  {
    path: '/games/groups/play',
    name: 'groups',
    component: () => import('./views/GroupsGameView.vue'),
  },
  {
    path: '/games/groups/archive/:day(\\d{4}-\\d{2}-\\d{2})',
    name: 'groups-archive',
    component: () => import('./views/GroupsGameView.vue'),
  },
]
