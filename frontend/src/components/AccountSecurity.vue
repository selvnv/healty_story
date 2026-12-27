<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { changePassword, deleteAccount, getRecoveryStatus, requestEmailVerification } from '@/api/auth'
import { ApiError } from '@/api/client'
import { clearLocalAuth, currentUser } from '@/auth'
import AppIcon from '@/components/AppIcon.vue'
import InfoHint from '@/components/InfoHint.vue'

const router = useRouter()
const action = ref<'password' | 'delete' | 'verify' | null>(null)
const recoveryAvailable = ref(false)
const emailSent = ref(false)

onMounted(async () => {
  try { recoveryAvailable.value = (await getRecoveryStatus()).available } catch { /* Optional feature */ }
})
const currentPassword = ref('')
const newPassword = ref('')
const repeatPassword = ref('')
const confirmed = ref(false)
const busy = ref(false)
const error = ref('')

function choose(next: typeof action.value): void {
  if (busy.value) return
  action.value = action.value === next ? null : next
  currentPassword.value = ''
  newPassword.value = ''
  repeatPassword.value = ''
  confirmed.value = false
  error.value = ''
}

async function submit(): Promise<void> {
  if (busy.value || !action.value) return
  if (action.value === 'password' && newPassword.value !== repeatPassword.value) {
    error.value = 'Пароли не совпадают'
    return
  }
  if (action.value === 'delete' && !confirmed.value) return
  error.value = ''
  busy.value = true
  const deleting = action.value === 'delete'
  try {
    if (deleting) await deleteAccount(currentPassword.value)
    else if (action.value === 'verify') {
      await requestEmailVerification(currentPassword.value)
      emailSent.value = true
      action.value = null
      currentPassword.value = ''
      return
    } else await changePassword(currentPassword.value, newPassword.value)
    currentPassword.value = ''
    newPassword.value = ''
    repeatPassword.value = ''
    clearLocalAuth()
    await router.replace({ name: 'login', query: { notice: deleting ? 'account-deleted' : 'password-changed' } })
  } catch (reason) {
    error.value = reason instanceof ApiError ? reason.message : 'Не удалось выполнить действие'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="profile-card account-security-card">
    <div class="profile-card-heading">
      <div class="profile-card-icon"><AppIcon name="profile" :size="27" /></div>
      <div class="heading-with-hint">
        <h2>Безопасность аккаунта</h2>
        <InfoHint label="Безопасность аккаунта" text="Для смены пароля и удаления аккаунта нужен текущий пароль. После действия все сеансы будут завершены." />
      </div>
    </div>

    <div v-if="recoveryAvailable" class="security-email-status">
      <span class="security-email">{{ currentUser?.email }}</span>
      <span v-if="currentUser?.email_verified" class="security-verified">Email подтверждён</span>
      <div v-else class="heading-with-hint">
        <span>Email не подтверждён</span>
        <InfoHint label="Восстановление пароля" text="Подтверди, что почта принадлежит тебе, пока можешь войти. Без подтверждения восстановление пароля по email недоступно." />
      </div>
      <button v-if="!currentUser?.email_verified" type="button" class="secondary-button" :aria-expanded="action === 'verify'" :disabled="busy" @click="choose('verify')">Подтвердить email</button>
    </div>
    <p v-if="emailSent" class="auth-info" role="status">Запрос принят. Проверь почту и открой ссылку в этом браузере, не выходя из аккаунта.</p>
    <div class="security-actions">
      <button class="secondary-button" type="button" :aria-expanded="action === 'password'" :disabled="busy" @click="choose('password')">Сменить пароль</button>
      <button class="danger-outline-button" type="button" :aria-expanded="action === 'delete'" :disabled="busy" @click="choose('delete')">Удалить аккаунт</button>
    </div>

    <form v-if="action" :key="action" class="profile-form security-form" @submit.prevent="submit">
      <p v-if="action === 'delete'" class="security-warning">Аккаунт, дневник, профиль, измерения веса и AI-отчёты будут удалены без возможности отмены. При необходимости сначала выгрузи дневник в аналитике. Ранее сделанные резервные копии и данные у внешнего AI-провайдера автоматически не удаляются.</p>
      <p v-else-if="action === 'password'" class="field-help">После смены пароля потребуется войти заново на всех устройствах.</p>
      <p v-else class="field-help">Отправим ссылку для подтверждения на {{ currentUser?.email }}.</p>
      <label class="profile-field">
        <span>Текущий пароль <span class="required-mark" aria-hidden="true">*</span></span>
        <input v-model="currentPassword" type="password" autocomplete="current-password" maxlength="128" required :disabled="busy" />
      </label>
      <template v-if="action === 'password'">
        <label class="profile-field">
          <span>Новый пароль <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model="newPassword" type="password" autocomplete="new-password" minlength="12" maxlength="128" placeholder="Не менее 12 символов" required :disabled="busy" />
        </label>
        <label class="profile-field">
          <span>Повтори новый пароль <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model="repeatPassword" type="password" autocomplete="new-password" minlength="12" maxlength="128" required :disabled="busy" />
        </label>
      </template>
      <label v-else-if="action === 'delete'" class="security-confirm">
        <input v-model="confirmed" type="checkbox" required :disabled="busy" />
        <span>Понимаю, что данные нельзя будет восстановить через приложение.</span>
      </label>
      <p v-if="error" class="profile-alert profile-alert-error" role="alert">{{ error }}</p>
      <div class="security-actions">
        <button :class="action === 'delete' ? 'danger-button' : 'primary-button'" type="submit" :disabled="busy || !currentPassword || (action === 'delete' ? !confirmed : action === 'password' ? !newPassword || !repeatPassword : false)">
          {{ busy ? 'Выполняем…' : action === 'delete' ? 'Удалить навсегда' : action === 'verify' ? 'Отправить ссылку' : 'Сохранить новый пароль' }}
        </button>
        <button class="secondary-button" type="button" :disabled="busy" @click="choose(action)">Отмена</button>
      </div>
    </form>
  </section>
</template>
