<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import AppIcon from './components/AppIcon.vue'
import { getReadinessStatus, type ReadinessStatus } from './api/system'
import { currentUser, signOut } from './auth'

const router = useRouter()
const apiStatus = ref<'checking' | 'ready' | 'unavailable'>('checking')
const readiness = ref<ReadinessStatus | null>(null)
const signingOut = ref(false)

const navigation = [
  { to: '/', label: 'Главная', icon: 'home' },
  { to: '/history', label: 'История', icon: 'history' },
  { to: '/analytics', label: 'Аналитика', icon: 'analytics' },
  { to: '/reports', label: 'Отчёты', icon: 'reports' },
  { to: '/profile', label: 'Профиль', icon: 'profile' },
]

async function logout(): Promise<void> {
  signingOut.value = true
  try {
    await signOut()
    await router.replace('/login')
  } finally {
    signingOut.value = false
  }
}

onMounted(async () => {
  try {
    readiness.value = await getReadinessStatus()
    apiStatus.value = 'ready'
  } catch {
    apiStatus.value = 'unavailable'
  }
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <RouterLink class="brand" to="/" aria-label="Health Tracker — главная">
        <span class="brand-mark">♥</span>
        <span>Health Tracker</span>
      </RouterLink>

      <div class="topbar-right">
        <span class="connection-status" :class="`is-${apiStatus}`">
          <span class="status-dot"></span>
          <span v-if="apiStatus === 'checking'">Проверяем API</span>
          <span v-else-if="apiStatus === 'ready'">Система работает</span>
          <span v-else>API недоступен</span>
        </span>
        <span v-if="currentUser" class="topbar-email">{{ currentUser.email }}</span>
        <button v-if="currentUser" class="icon-button signout-button" type="button" title="Выйти" :disabled="signingOut" @click="logout">
          <AppIcon name="logout" />
        </button>
      </div>
    </header>

    <main class="main-content" :class="{ 'auth-main-content': !currentUser }">
      <RouterView />
    </main>

    <nav v-if="currentUser" class="bottom-nav" aria-label="Основная навигация">
      <RouterLink v-for="item in navigation" :key="item.to" :to="item.to" class="nav-item">
        <AppIcon :name="item.icon" :size="21" />
        <span>{{ item.label }}</span>
      </RouterLink>
    </nav>

    <footer class="app-footer">
      <span>Health Tracker · проект в разработке</span>
      <span v-if="readiness">API v0.4.0 · БД подключена</span>
    </footer>
  </div>
</template>
