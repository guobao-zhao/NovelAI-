import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('../views/HomeView.vue'),
    },
    {
      path: '/classic',
      name: 'classic',
      component: () => import('../views/ClassicView.vue'),
    },
    {
      path: '/outline',
      name: 'outline',
      component: () => import('../views/OutlineView.vue'),
    },
    {
      path: '/my-chapters',
      name: 'myChapters',
      component: () => import('../views/MyChaptersView.vue'),
    },
    {
      path: '/revise/:id',
      name: 'revise',
      component: () => import('../views/ReviseView.vue'),
    },
    {
      path: '/chat',
      name: 'chat',
      component: () => import('../views/ChatView.vue'),
    },
  ],
})

export default router
