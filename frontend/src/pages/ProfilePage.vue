<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ApiError } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'
import InfoHint from '@/components/InfoHint.vue'
import AccountSecurity from '@/components/AccountSecurity.vue'
import { groupTimezones } from '@/utils/timezones'
import {
  addWeightRecord,
  getProfile,
  getWeightRecords,
  removeWeightRecord,
  saveProfile,
  type Gender,
  type WeightRecord,
} from '@/api/profile'

const emit = defineEmits<{ 'timezone-changed': [] }>()

const profile = reactive<{
  gender: Extract<Gender, 'male' | 'female' | null>
  birth_date: string
  health_conditions: string
  timezone: string
}>({
  gender: null,
  birth_date: '',
  health_conditions: '',
  timezone: 'UTC',
})

const records = ref<WeightRecord[]>([])
const weightInput = ref('')
const loading = ref(true)
const savingProfile = ref(false)
const savingWeight = ref(false)
const deletingId = ref<string | null>(null)
const error = ref('')
const success = ref('')
const weightError = ref('')
const savedTimezone = ref('UTC')

const localTimezone = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
const timezoneGroups = computed(() => groupTimezones(savedTimezone.value, localTimezone))
const latestWeight = computed(() => records.value[0] ?? null)
const now = new Date()
const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`

function errorMessage(reason: unknown, fallback: string): string {
  return reason instanceof ApiError ? reason.message : fallback
}

function formatWeight(value: string | number): string {
  return new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 1, maximumFractionDigits: 2 }).format(Number(value))
}

function formatDateTime(value: string): string {
  const options: Intl.DateTimeFormatOptions = {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: savedTimezone.value,
  }
  try {
    return new Intl.DateTimeFormat('ru-RU', options).format(new Date(value))
  } catch {
    return new Intl.DateTimeFormat('ru-RU').format(new Date(value))
  }
}

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const [savedProfile, savedWeights] = await Promise.all([getProfile(), getWeightRecords()])
    profile.gender = savedProfile.gender === 'male' || savedProfile.gender === 'female' ? savedProfile.gender : null
    profile.birth_date = savedProfile.birth_date ?? ''
    profile.health_conditions = savedProfile.health_conditions ?? ''
    // UTC is a valid explicit setting; never replace the saved zone with the browser zone.
    savedTimezone.value = savedProfile.timezone
    profile.timezone = savedProfile.timezone
    records.value = savedWeights
  } catch (reason) {
    error.value = errorMessage(reason, 'Не удалось загрузить профиль')
  } finally {
    loading.value = false
  }
}

async function submitProfile(): Promise<void> {
  error.value = ''
  success.value = ''
  savingProfile.value = true
  try {
    const saved = await saveProfile({
      gender: profile.gender,
      birth_date: profile.birth_date || null,
      health_conditions: profile.health_conditions.trim() || null,
      timezone: profile.timezone,
    })
    const timezoneChanged = savedTimezone.value !== saved.timezone
    savedTimezone.value = saved.timezone
    profile.timezone = saved.timezone
    if (timezoneChanged) emit('timezone-changed')
    success.value = 'Профиль сохранён'
  } catch (reason) {
    error.value = errorMessage(reason, 'Не удалось сохранить профиль')
  } finally {
    savingProfile.value = false
  }
}

async function submitWeight(): Promise<void> {
  weightError.value = ''
  // Keep the field robust if a future input component supplies a number rather than a string.
  const normalized = String(weightInput.value ?? '').trim().replace(',', '.')
  const value = Number(normalized)
  if (
    !normalized ||
    !/^\d{1,3}(\.\d{1,2})?$/.test(normalized) ||
    !Number.isFinite(value) ||
    value <= 0 ||
    value > 500
  ) {
    weightError.value = 'Укажи вес от 0,01 до 500 кг, не более двух знаков после запятой'
    return
  }
  savingWeight.value = true
  try {
    const created = await addWeightRecord(value)
    records.value = [created, ...records.value].slice(0, 50)
    weightInput.value = ''
  } catch (reason) {
    weightError.value = errorMessage(reason, 'Не удалось добавить измерение')
  } finally {
    savingWeight.value = false
  }
}

async function deleteWeight(id: string): Promise<void> {
  if (!window.confirm('Удалить это измерение веса?')) return
  weightError.value = ''
  deletingId.value = id
  try {
    await removeWeightRecord(id)
    records.value = records.value.filter((record) => record.id !== id)
  } catch (reason) {
    weightError.value = errorMessage(reason, 'Не удалось удалить измерение')
  } finally {
    deletingId.value = null
  }
}

onMounted(load)
</script>

<template>
  <section class="profile-page">
    <p v-if="error" class="profile-alert profile-alert-error" role="alert">{{ error }}</p>
    <p v-if="success" class="profile-alert profile-alert-success" role="status">{{ success }}</p>

    <div v-if="loading" class="profile-loading">Загружаем профиль…</div>

    <div v-else class="profile-grid">
      <section class="profile-card profile-details-card">
        <div class="profile-card-heading">
          <div class="profile-card-icon"><AppIcon name="profile" :size="27" /></div>
          <div>
            <div class="heading-with-hint">
              <h2>Личные сведения</h2>
              <InfoHint label="Личные сведения" text="Пол, дата рождения и сведения о здоровье необязательны. Данные профиля доступны после авторизации и не отправляются нейросети автоматически." />
            </div>
          </div>
        </div>

        <form class="profile-form" @submit.prevent="submitProfile">
          <label class="profile-field">
            <span>Пол</span>
            <select v-model="profile.gender">
              <option value="male">Мужской</option>
              <option value="female">Женский</option>
              <option :value="null">Не указан</option>
            </select>
          </label>

          <label class="profile-field">
            <span>Дата рождения</span>
            <input v-model="profile.birth_date" type="date" :max="today" />
          </label>

          <label class="profile-field">
            <span>Известные проблемы со здоровьем</span>
            <textarea
              v-model="profile.health_conditions"
              rows="5"
              maxlength="5000"
              placeholder="Можно указать хронические состояния, особенности или другую важную информацию…"
            ></textarea>
            <small class="field-counter">{{ profile.health_conditions.length }} / 5000</small>
          </label>

          <div class="profile-field">
            <div class="heading-with-hint">
              <label for="profile-timezone">Часовой пояс <span class="required-mark" aria-hidden="true">*</span></label>
              <InfoHint label="Часовой пояс" text="Определяет, когда начинается новый день в дневнике. Влияет на расчёт периодов статистики и отображение времени измерений веса. Даты ранее сохранённых записей не меняются." />
            </div>
            <select id="profile-timezone" v-model="profile.timezone" required>
              <optgroup v-for="group in timezoneGroups" :key="group.label" :label="group.label">
                <option v-for="option in group.options" :key="option.value" :value="option.value">{{ option.label }}</option>
              </optgroup>
            </select>
          </div>

          <button class="primary-button profile-save-button" type="submit" :disabled="savingProfile">
            {{ savingProfile ? 'Сохраняем…' : 'Сохранить профиль' }}
          </button>
        </form>
      </section>

      <div class="profile-side-column">
        <section class="profile-card weight-card">
          <div class="profile-card-heading">
            <div class="profile-card-icon weight-icon"><AppIcon name="weight" :size="27" /></div>
            <div>
              <div class="heading-with-hint">
                <h2>История веса</h2>
                <InfoHint label="История веса" text="Измерения сохраняются отдельно и не меняют прошлые записи." />
              </div>
            </div>
          </div>

          <div class="current-weight-panel">
            <span class="current-weight-label">Последнее измерение</span>
            <strong v-if="latestWeight">{{ formatWeight(latestWeight.weight_kg) }} <small>кг</small></strong>
            <strong v-else class="weight-empty-value">—</strong>
            <span v-if="latestWeight" class="current-weight-date">{{ formatDateTime(latestWeight.measured_at) }}</span>
            <span v-else class="current-weight-date">Измерений пока нет</span>
          </div>

          <form class="weight-entry-form" @submit.prevent="submitWeight">
            <label class="profile-field" for="weight-value">
              <span>Добавить измерение, кг <span class="required-mark" aria-hidden="true">*</span></span>
              <input id="weight-value" v-model="weightInput" type="text" inputmode="decimal" autocomplete="off" placeholder="Например, 72.5" required />
            </label>
            <button class="secondary-button" type="submit" :disabled="savingWeight || !weightInput">
              {{ savingWeight ? 'Добавляем…' : '+ Добавить' }}
            </button>
          </form>
          <p v-if="weightError" class="profile-alert profile-alert-error weight-error" role="alert">{{ weightError }}</p>

          <div class="weight-history-heading">
            <h3>Последние измерения</h3>
            <span>{{ records.length }}</span>
          </div>
          <div v-if="records.length" class="weight-history-list">
            <div v-for="record in records" :key="record.id" class="weight-history-item">
              <div class="weight-history-mark"><AppIcon name="weight" :size="20" /></div>
              <div class="weight-history-info">
                <strong>{{ formatWeight(record.weight_kg) }} кг</strong>
                <span>{{ formatDateTime(record.measured_at) }}</span>
              </div>
              <button
                class="weight-delete-button"
                type="button"
                :aria-label="`Удалить измерение от ${formatDateTime(record.measured_at)}`"
                :disabled="deletingId === record.id"
                @click="deleteWeight(record.id)"
              ><AppIcon name="trash" :size="18" /></button>
            </div>
          </div>
          <div v-else class="weight-history-empty">Добавь первое измерение, чтобы начать историю.</div>
          <p v-if="records.length >= 50" class="field-help weight-limit-note">Показаны последние 50 измерений.</p>
        </section>

        <AccountSecurity />
      </div>
    </div>
  </section>
</template>
