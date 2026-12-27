<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { signIn } from '@/auth'

const router = useRouter()
const route = useRoute()
const notice = computed(() => (({
  'password-changed': 'Пароль изменён. Войди с новым паролем.',
  'account-deleted': 'Аккаунт и его данные удалены.',
  'password-reset': 'Пароль восстановлен. Войди с новым паролем.',
} as Record<string, string>)[String(route.query.notice)] ?? ''))
const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

async function submit(): Promise<void> {
  error.value = ''
  loading.value = true
  try {
    await signIn({ email: email.value, password: password.value })
    await router.replace('/')
  } catch (reason) {
    error.value = reason instanceof ApiError ? reason.message : 'Не удалось выполнить вход'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="auth-layout">
    <div class="auth-art" aria-hidden="true">
      <div class="auth-art-sun"></div>
      <div class="auth-art-tower auth-art-tower-one"></div>
      <div class="auth-art-tower auth-art-tower-two"></div>
      <div class="auth-art-bridge"></div>
      <div class="auth-art-copy">
        <span class="eyebrow">A QUIET SPACE FOR YOURSELF</span>
        <h1>Забота о себе<br />в своём ритме.</h1>
        <p>Небольшие наблюдения сегодня — более ясная картина со временем.</p>
      </div>
    </div>

    <div class="auth-card">
      <img class="auth-brand-mark" src="/icons/brand-leaf.png" alt="" />
      <p class="eyebrow">С ВОЗВРАЩЕНИЕМ</p>
      <h2>Войти в Health Tracker</h2>
      <p class="auth-description">Продолжи вести дневник своего состояния.</p>

      <p v-if="notice" class="auth-info" role="status">{{ notice }}</p>
      <form class="auth-form" @submit.prevent="submit">
        <label class="auth-field">
          <span>Email <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model.trim="email" type="email" autocomplete="email" autocapitalize="none" placeholder="you@example.com" required maxlength="254" />
        </label>
        <label class="auth-field">
          <span>Пароль <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model="password" type="password" autocomplete="current-password" placeholder="Твой пароль" required minlength="12" maxlength="128" />
        </label>
        <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
        <button class="primary-button auth-submit" type="submit" :disabled="loading || !email || !password">
          {{ loading ? 'Входим…' : 'Войти' }}
        </button>
      </form>

      <p class="auth-switch"><RouterLink to="/forgot-password">Забыли пароль?</RouterLink></p>
      <p class="auth-switch">Первый запуск? <RouterLink to="/register">Создать аккаунт</RouterLink></p>
      <p class="auth-privacy">Твои записи доступны только после авторизации.</p>
    </div>
  </section>
</template>
