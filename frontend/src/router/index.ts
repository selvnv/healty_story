import { createRouter, createWebHistory } from 'vue-router'
import DashboardPage from '@/pages/DashboardPage.vue'
import PlaceholderPage from '@/pages/PlaceholderPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: DashboardPage },
    {
      path: '/:section(history|analytics|reports|profile)',
      name: 'placeholder',
      component: PlaceholderPage,
    },
  ],
})

export default router
