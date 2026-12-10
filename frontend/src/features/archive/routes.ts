// Routes of the Archive feature.
import type { RouteRecordRaw } from 'vue-router'

export const archiveRoutes: RouteRecordRaw[] = [
  {
    path: '/archive',
    name: 'archive',
    component: () => import('./views/ArchiveView.vue'),
  },
]
