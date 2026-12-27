import { createRouter, createWebHistory } from 'vue-router'
import DashboardPage from '@/pages/DashboardPage.vue'
import ReportsPage from '@/pages/ReportsPage.vue'
import HistoryPage from '@/pages/HistoryPage.vue'
import JournalEntryPage from '@/pages/JournalEntryPage.vue'
import LoginPage from '@/pages/auth/LoginPage.vue'
import RegisterPage from '@/pages/auth/RegisterPage.vue'
import RecoveryPage from '@/pages/auth/RecoveryPage.vue'
import ProfilePage from '@/pages/ProfilePage.vue'
import AnalyticsPage from '@/pages/AnalyticsPage.vue'
import { currentUser, initializeAuth } from '@/auth'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior(_to, _from, savedPosition) {
    return savedPosition ?? { top: 0 }
  },
  routes: [
    { path: '/login', name: 'login', component: LoginPage, meta: { guestOnly: true } },
    { path: '/forgot-password', name: 'forgot-password', component: RecoveryPage, props: { mode: 'request' } },
    { path: '/reset-password', name: 'reset-password', component: RecoveryPage, props: { mode: 'reset' } },
    { path: '/verify-email', name: 'verify-email', component: RecoveryPage, props: { mode: 'verify' } },
    { path: '/register', name: 'register', component: RegisterPage, meta: { guestOnly: true } },
    { path: '/', name: 'home', component: DashboardPage, meta: { requiresAuth: true } },
    { path: '/profile', name: 'profile', component: ProfilePage, meta: { requiresAuth: true } },
    { path: '/analytics', name: 'analytics', component: AnalyticsPage, meta: { requiresAuth: true } },
    { path: '/history', name: 'history', component: HistoryPage, meta: { requiresAuth: true } },
    {
      path: '/journal/:entryDate',
      name: 'journal-entry',
      component: JournalEntryPage,
      props: (route) => ({ entryDate: String(route.params.entryDate) }),
      meta: { requiresAuth: true },
    },
    {
      path: '/reports',
      name: 'reports',
      component: ReportsPage,
      meta: { requiresAuth: true },
    },
  ],
})

router.beforeEach(async (to) => {
  await initializeAuth()
  if (to.meta.requiresAuth && !currentUser.value) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && currentUser.value) {
    return { name: 'home' }
  }
  return true
})

export default router
