import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('../views/HomeView.vue'),
      meta: { requiresAuth: false }
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/LoginView.vue'),
      meta: { requiresAuth: false }
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('../views/RegisterView.vue'),
      meta: { requiresAuth: false }
    },
    {
      path: '/profile',
      name: 'profile',
      component: () => import('../views/UserProfileView.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/classic',
      name: 'classic',
      component: () => import('../views/ClassicView.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/outline',
      name: 'outline',
      component: () => import('../views/OutlineView.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/my-chapters',
      name: 'myChapters',
      component: () => import('../views/MyChaptersView.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/revise/:id',
      name: 'revise',
      component: () => import('../views/ReviseView.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/chat',
      name: 'chat',
      component: () => import('../views/ChatView.vue'),
      meta: { requiresAuth: true }
    },
  ],
})

// 路由守卫：检查登录状态
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  
  // 需要认证的路由
  if (to.meta.requiresAuth && !token) {
    ElMessage.warning('请先登录')
    next('/login')
  } else {
    next()
  }
})

export default router
