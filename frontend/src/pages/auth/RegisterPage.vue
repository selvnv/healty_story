<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { getRegistrationStatus } from '@/api/auth'
import { signUp } from '@/auth'

const router = useRouter()
const email = ref('')
const password = ref('')
const passwordConfirm = ref('')
const loading = ref(false)
const checking = ref(true)
const registrationAvailable = ref(false)
const error = ref('')

onMounted(async () => {
  try {
    const status = await getRegistrationStatus()
    registrationAvailable.value = status.registration_available
  } catch {
    error.value = 'Не удалось проверить доступность регистрации'
  } finally {
    checking.value = false
  }
})

async function submit(): Promise<void> {
  error.value = ''
  if (password.value !== passwordConfirm.value) {
    error.value = 'Пароли не совпадают'
    return
  }
  if (password.value.length < 12) {
    error.value = 'Пароль должен содержать не менее 12 символов'
    return
  }

  loading.value = true
  try {
    await signUp({ email: email.value, password: password.value })
    await router.replace('/')
  } catch (reason) {
    error.value = reason instanceof ApiError ? reason.message : 'Не удалось создать аккаунт'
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
        <span class="eyebrow">YOUR PERSONAL WELLBEING JOURNAL</span>
        <h1>Замечай.<br />Записывай.<br />Понимай.</h1>
        <p>Без оценок и давления. Только твои наблюдения и их динамика.</p>
      </div>
    </div>

    <div class="auth-card">
      <img class="auth-brand-mark" src="/icons/brand-leaf.png" alt="" />
      <p class="eyebrow">НОВЫЙ АККАУНТ</p>
      <h2>Создать аккаунт</h2>
      <p class="auth-description">Начни с коротких ежедневных записей.</p>

      <div v-if="checking" class="auth-info">Проверяем доступность регистрации…</div>
      <div v-else-if="!registrationAvailable" class="auth-info">
        Регистрация сейчас закрыта. Попроси владельца приложения временно включить её в настройках сервера.
      </div>
      <form v-else class="auth-form" @submit.prevent="submit">
        <label class="auth-field">
          <span>Email <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model.trim="email" type="email" autocomplete="email" autocapitalize="none" placeholder="you@example.com" required maxlength="254" />
        </label>
        <label class="auth-field">
          <span>Пароль <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model="password" type="password" autocomplete="new-password" placeholder="Не менее 12 символов" required minlength="12" maxlength="128" />
        </label>
        <label class="auth-field">
          <span>Повтори пароль <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model="passwordConfirm" type="password" autocomplete="new-password" placeholder="Повтори пароль" required minlength="12" maxlength="128" />
        </label>
        <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
        <button class="primary-button auth-submit" type="submit" :disabled="loading || !email || !password || !passwordConfirm">
          {{ loading ? 'Создаём аккаунт…' : 'Создать аккаунт' }}
        </button>
      </form>

      <p class="auth-switch">Уже есть аккаунт? <RouterLink to="/login">Войти</RouterLink></p>
      <p class="auth-privacy">Используй уникальный пароль, который не применяешь на других сайтах.</p>
    </div>
  </section>
</template>
