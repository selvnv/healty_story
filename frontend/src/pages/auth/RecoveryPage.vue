<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { getRecoveryStatus, requestPasswordReset, resetPassword, verifyEmail } from '@/api/auth'
import { clearLocalAuth, currentUser } from '@/auth'

const props = defineProps<{ mode: 'request' | 'reset' | 'verify' }>()
const route = useRoute()
const router = useRouter()
const code = new URLSearchParams(route.hash.slice(1)).get('token') ?? ''
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const checked = ref(false)
const available = ref(false)
const busy = ref(false)
const error = ref('')
const success = ref(false)
const title = computed(() => ({
  request: 'Восстановление пароля',
  reset: 'Новый пароль',
  verify: 'Подтверждение email',
}[props.mode]))

onMounted(async () => {
  // The fragment never reaches Nginx or the server. Immediately remove it
  // from the visible URL; the raw token stays only in component memory.
  if (route.hash) await router.replace({ path: route.path, query: route.query, hash: '' })
  try {
    available.value = (await getRecoveryStatus()).available
  } catch {
    error.value = 'Не удалось проверить доступность восстановления'
  } finally {
    checked.value = true
  }
})

async function submit(): Promise<void> {
  if (busy.value || !available.value) return
  if (props.mode === 'reset' && password.value !== confirmPassword.value) {
    error.value = 'Пароли не совпадают'
    return
  }
  busy.value = true
  error.value = ''
  try {
    if (props.mode === 'request') {
      await requestPasswordReset(email.value)
      success.value = true
    } else if (props.mode === 'reset') {
      await resetPassword(code, password.value)
      password.value = ''
      confirmPassword.value = ''
      clearLocalAuth()
      await router.replace({ name: 'login', query: { notice: 'password-reset' } })
    } else {
      currentUser.value = await verifyEmail(code)
      success.value = true
    }
  } catch (reason) {
    error.value = reason instanceof ApiError ? reason.message : 'Не удалось выполнить действие'
  } finally {
    busy.value = false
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
        <h1>Твой личный<br />дневник.</h1>
      </div>
    </div>
    <div class="auth-card">
      <img class="auth-brand-mark" src="/icons/brand-leaf.png" alt="" />
      <h2>{{ title }}</h2>
      <p v-if="!checked" class="auth-info">Проверяем доступность…</p>
      <p v-else-if="!available && !error" class="auth-info">Восстановление по email пока не настроено. Обратись к владельцу сервиса.</p>
      <p v-else-if="success" class="auth-info" role="status">{{ mode === 'verify' ? 'Email подтверждён. Теперь можно восстановить пароль через почту.' : 'Если адрес принадлежит подтверждённому аккаунту, письмо будет отправлено. Проверь также папку «Спам».' }}</p>
      <p v-else-if="mode !== 'request' && !code" class="auth-info">Ссылка отсутствует или уже открывалась. Открой её заново из письма.</p>
      <p v-else-if="mode === 'verify' && !currentUser" class="auth-info">Открой ссылку в браузере, где выполнен вход в аккаунт, для которого запрашивалось подтверждение.</p>
      <form v-else-if="available" class="auth-form" @submit.prevent="submit">
        <template v-if="mode === 'request'">
          <label class="auth-field">
            <span>Email <span class="required-mark" aria-hidden="true">*</span></span>
            <input v-model.trim="email" type="email" autocomplete="email" maxlength="254" required :disabled="busy" />
          </label>
        </template>
        <template v-else-if="mode === 'reset'">
          <label class="auth-field">
            <span>Новый пароль <span class="required-mark" aria-hidden="true">*</span></span>
            <input v-model="password" type="password" autocomplete="new-password" minlength="12" maxlength="128" placeholder="Не менее 12 символов" required :disabled="busy" />
          </label>
          <label class="auth-field">
            <span>Повтори пароль <span class="required-mark" aria-hidden="true">*</span></span>
            <input v-model="confirmPassword" type="password" autocomplete="new-password" minlength="12" maxlength="128" required :disabled="busy" />
          </label>
        </template>
        <p v-else class="auth-description">Подтверди адрес {{ currentUser?.email }} для восстановления доступа к аккаунту.</p>
        <button class="primary-button auth-submit" type="submit" :disabled="busy">
          {{ busy ? 'Выполняем…' : mode === 'request' ? 'Получить ссылку' : mode === 'reset' ? 'Сохранить пароль' : 'Подтвердить email' }}
        </button>
      </form>
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
      <p class="auth-switch">
        <RouterLink v-if="currentUser" to="/profile">Вернуться в профиль</RouterLink>
        <RouterLink v-else to="/login">Вернуться ко входу</RouterLink>
      </p>
    </div>
  </section>
</template>
