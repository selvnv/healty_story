<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import AppIcon from './components/AppIcon.vue'
import { getReadinessStatus } from './api/system'
import { getTodayEntry } from './api/journal'
import { currentUser, signOut } from './auth'

const router = useRouter()
const route = useRoute()
const apiStatus = ref<'checking' | 'ready' | 'unavailable'>('checking')
const signingOut = ref(false)
const logoutError = ref('')
const todayDate = ref('')
const isDashboard = computed(() => route.name === 'home')

const navigation = [
  { to: '/', label: 'Главная', icon: 'home' },
  { to: '/history', label: 'История', icon: 'history' },
  { to: '/analytics', label: 'Аналитика', icon: 'analytics' },
  { to: '/reports', label: 'AI-отчёты', icon: 'reports' },
  { to: '/profile', label: 'Профиль', icon: 'profile' },
]

const pageContexts: Record<string, { title: string; description: string }> = {
  home: { title: 'Привет!', description: 'Как ты себя чувствуешь сегодня?' },
  history: { title: 'История записей', description: 'Календарь твоих ежедневных наблюдений.' },
  'journal-entry': { title: 'Запись в дневнике', description: 'Просмотр и редактирование состояния за день.' },
  analytics: { title: 'Аналитика', description: 'Сводка и динамика по сохранённым отметкам.' },
  reports: { title: 'AI-отчёты', description: 'Отчёт по дневнику, не медицинское заключение.' },
  profile: { title: 'Профиль', description: 'Личные сведения, настройки и история веса.' },
}
const pageContext = computed(() => pageContexts[String(route.name)] ?? { title: 'Health Tracker', description: '' })
const todayLabel = computed(() => new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric', month: 'long', year: 'numeric', weekday: 'short',
}).format(todayDate.value ? new Date(`${todayDate.value}T12:00:00`) : new Date()))

async function logout(): Promise<void> {
  signingOut.value = true
  logoutError.value = ''
  try {
    await signOut()
    await router.replace('/login')
  } catch {
    logoutError.value = 'Не удалось выйти. Попробуй ещё раз.'
  } finally {
    signingOut.value = false
  }
}

// Keep one shared banner; refresh the date and API status without clearing them
// on each navigation. The journal's local date follows the user's profile.
watch([() => currentUser.value?.id, () => route.name], ([userId], previous, onCleanup) => {
  let active = true
  onCleanup(() => { active = false })
  if (!userId) {
    todayDate.value = ''
    apiStatus.value = 'checking'
    return
  }
  if (userId !== previous?.[0]) {
    todayDate.value = ''
    apiStatus.value = 'checking'
  }
  void getReadinessStatus().then(
    () => { if (active) apiStatus.value = 'ready' },
    () => { if (active) apiStatus.value = 'unavailable' },
  )
  void getTodayEntry().then(
    (response) => { if (active) todayDate.value = response.entry_date },
    () => { /* Keep the last known journal date, or the browser date. */ },
  )
}, { immediate: true })
</script>

<template>
  <div class="app-shell" :class="{ 'auth-shell': !currentUser }">
    <aside v-if="currentUser" class="desktop-sidebar">
      <RouterLink class="sidebar-brand" to="/" aria-label="Health Tracker — главная">
        <img class="brand-pixel-heart" src="/icons/brand-leaf.png" alt="" />
        <span class="sidebar-brand-name">Health<br />Tracker</span>
      </RouterLink>
      <nav class="side-nav" aria-label="Основная навигация">
        <RouterLink
          v-for="item in navigation"
          :key="item.to"
          :to="item.to"
          class="side-nav-item"
          :class="{ 'is-active': route.path === item.to || (item.to === '/history' && route.path.startsWith('/journal')) || (item.to === '/reports' && route.path.startsWith('/reports')) }"
        >
          <AppIcon :name="item.icon" :size="21" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>
      <div class="sidebar-bottom">
        <div class="sidebar-pixel-scene" aria-hidden="true"></div>
      </div>
    </aside>

    <div class="app-content-shell">
      <header v-if="currentUser" class="app-topbar is-illustrated" :class="{ 'is-dashboard': isDashboard }">
        <div :key="String(route.name)" class="topbar-page-context period-swap">
          <h1>{{ pageContext.title }}</h1>
          <p v-if="pageContext.description">{{ pageContext.description }}</p>
        </div>
        <div class="topbar-meta">
          <span class="topbar-date"><AppIcon name="calendar" :size="18" />{{ todayLabel }}</span>
          <span class="connection-status" :class="`is-${apiStatus}`" role="status">
            <span class="status-dot"></span>
            <span class="status-label">{{ apiStatus === 'ready' ? 'На связи' : apiStatus === 'unavailable' ? 'Нет связи' : 'Проверка…' }}</span>
          </span>
        </div>
        <div class="topbar-account">
          <RouterLink class="topbar-user" to="/profile" :title="currentUser.email" :aria-label="`Профиль: ${currentUser.email}`">
            <span class="user-avatar"><img class="profile-avatar-img" src="/icons/avatar-default.png" alt="" width="40" height="40" /></span>
            <span class="topbar-user-email">{{ currentUser.email }}</span>
          </RouterLink>
          <button class="topbar-logout" type="button" :disabled="signingOut" @click="logout">
            <AppIcon name="logout" :size="20" />
            <span>{{ signingOut ? 'Выходим…' : 'Выйти' }}</span>
          </button>
        </div>
        <p v-if="logoutError" class="topbar-error" role="alert">{{ logoutError }}</p>
      </header>
      <header v-else class="auth-topbar">
        <RouterLink class="brand" to="/login" aria-label="Health Tracker">
          <img class="brand-pixel-heart" src="/icons/brand-leaf.png" alt="" />
          <span>Health Tracker</span>
        </RouterLink>
        <span class="auth-topbar-caption">ТВОЙ ДНЕВНИК САМОЧУВСТВИЯ</span>
      </header>

      <main class="main-content" :class="{ 'auth-main-content': !currentUser }">
        <RouterView v-slot="{ Component, route: renderedRoute }">
          <Transition name="page">
            <component :is="Component" :key="renderedRoute.path" />
          </Transition>
        </RouterView>
      </main>
    </div>

    <nav v-if="currentUser" class="mobile-nav" aria-label="Основная навигация">
      <RouterLink v-for="item in navigation" :key="item.to" :to="item.to" class="mobile-nav-item" :class="{ 'is-active': route.path === item.to || (item.to === '/history' && route.path.startsWith('/journal')) || (item.to === '/reports' && route.path.startsWith('/reports')) }">
        <AppIcon :name="item.icon" :size="20" />
        <span>{{ item.label === 'AI-отчёты' ? 'Отчёты' : item.label }}</span>
      </RouterLink>
    </nav>
  </div>
</template>
