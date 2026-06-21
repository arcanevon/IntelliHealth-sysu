import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import Layout from '../layout/Layout.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'login',
      component: HomeView,
      meta: { requiresAuth: false },
    },
    {
      path: '/app',
      component: Layout,
      redirect: '/app/dashboard',
      meta: { requiresAuth: true },
      children: [
        {
          path: 'dashboard',
          name: 'dashboard',
          component: () => import('../views/Dashboard.vue'),
        },
        {
          path: 'entry',
          name: 'entry',
          component: () => import('../views/DataEntry.vue'),
        },
        {
          path: 'history',
          name: 'history',
          component: () => import('../views/HistoryData.vue'),
        },
        {
          path: 'import',
          name: 'import',
          component: () => import('../views/CsvImport.vue'),
        },
        {
          path: 'plan',
          name: 'plan',
          component: () => import('../views/HealthPlan.vue'),
        },
        {
          path: 'chat',
          name: 'chat',
          component: () => import('../views/AiChat.vue'),
        },
        {
          path: 'chat-history',
          name: 'chat-history',
          component: () => import('../views/ChatHistory.vue'),
        },
      ],
    },
  ],
})

/* ============ 路由守卫：未登录拦截 ============ */
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')

  if (to.meta.requiresAuth !== false && !token) {
    // 需要登录但无 token → 跳回登录页
    next('/')
  } else if (to.path === '/' && token) {
    // 已登录访问登录页 → 直接跳转看板
    next('/app/dashboard')
  } else {
    next()
  }
})

export default router
