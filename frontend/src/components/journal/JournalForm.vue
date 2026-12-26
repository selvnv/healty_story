<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ApiError } from '@/api/client'
import PixelMoodIcon from '@/components/PixelMoodIcon.vue'
import AppIcon from '@/components/AppIcon.vue'
import InfoHint from '@/components/InfoHint.vue'
import {
  getJournalEntry,
  getTodayEntry,
  saveJournalEntry,
  type JournalEntry,
} from '@/api/journal'

const props = defineProps<{
  entryDate?: string
  title?: string
  eyebrow?: string
}>()

const emit = defineEmits<{
  loaded: [entryDate: string]
  saved: [entry: JournalEntry]
}>()

const moods = [
  { value: 1, sprite: 'mood-1', label: 'Плохо' },
  { value: 2, sprite: 'mood-2', label: 'Так себе' },
  { value: 3, sprite: 'mood-3', label: 'Хорошо' },
  { value: 4, sprite: 'mood-4', label: 'Отлично' },
]

const conditions = [
  { value: 1, sprite: 'physical-1', label: 'Плохо' },
  { value: 2, sprite: 'physical-2', label: 'Слабо' },
  { value: 3, sprite: 'physical-3', label: 'Хорошо' },
  { value: 4, sprite: 'physical-4', label: 'Отлично' },
]

const selectedDate = ref('')
const mood = ref<number | null>(null)
const physicalState = ref<number | null>(null)
const comment = ref('')
const loading = ref(true)
const saving = ref(false)
const hasEntry = ref(false)
const error = ref('')
const success = ref('')

const formattedDate = computed(() => {
  if (!selectedDate.value) return ''
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric', weekday: 'long',
  }).format(new Date(`${selectedDate.value}T12:00:00`))
})

const isTodayMode = computed(() => !props.entryDate)
const heading = computed(() => props.title ?? (isTodayMode.value ? 'Состояние на сегодня' : 'Запись за день'))
const eyebrowText = computed(() => props.eyebrow ?? (isTodayMode.value ? 'ЕЖЕДНЕВНАЯ ЗАПИСЬ' : 'РЕДАКТИРОВАНИЕ ЗАПИСИ'))

async function loadEntry(): Promise<void> {
  loading.value = true
  error.value = ''
  success.value = ''
  try {
    let entry: JournalEntry | null
    if (props.entryDate) {
      selectedDate.value = props.entryDate
      entry = await getJournalEntry(props.entryDate)
    } else {
      const response = await getTodayEntry()
      selectedDate.value = response.entry_date
      entry = response.entry
    }

    hasEntry.value = entry !== null
    mood.value = entry?.mood ?? null
    physicalState.value = entry?.physical_state ?? null
    comment.value = entry?.comment ?? ''
    emit('loaded', selectedDate.value)
  } catch (cause) {
    error.value = cause instanceof ApiError ? cause.message : 'Не удалось загрузить запись. Попробуй обновить страницу.'
  } finally {
    loading.value = false
  }
}

async function submitEntry(): Promise<void> {
  if (!selectedDate.value || mood.value === null || physicalState.value === null) return

  saving.value = true
  error.value = ''
  success.value = ''
  try {
    const entry = await saveJournalEntry(selectedDate.value, {
      mood: mood.value,
      physical_state: physicalState.value,
      comment: comment.value.trim() || null,
    })
    hasEntry.value = true
    success.value = 'Запись сохранена'
    emit('saved', entry)
  } catch (cause) {
    error.value = cause instanceof ApiError ? cause.message : 'Не удалось сохранить запись. Попробуй ещё раз.'
  } finally {
    saving.value = false
  }
}

watch(() => props.entryDate, () => { void loadEntry() })
onMounted(() => { void loadEntry() })
</script>

<template>
  <section class="entry-card journal-form-card" aria-labelledby="entry-title">
    <div class="section-heading">
      <div class="journal-heading-copy">
        <AppIcon name="clipboard" :size="30" />
        <div>
          <p v-if="!isTodayMode || props.eyebrow" class="eyebrow">{{ eyebrowText }}</p>
          <div class="heading-with-hint">
            <h2 id="entry-title">{{ heading }}</h2>
            <InfoHint label="Запись в дневнике" :text="hasEntry ? 'Запись за эту дату уже существует — сохранение заменит предыдущие значения.' : 'Запись можно будет отредактировать позже. Пропущенные дни не отмечаются.'" />
          </div>
          <p v-if="selectedDate && !isTodayMode" class="journal-entry-date">{{ formattedDate }}</p>
        </div>
      </div>
      <span v-if="!loading && !error" class="today-pill">{{ hasEntry ? 'Сохранено' : 'Новая запись' }}</span>
    </div>

    <div v-if="loading" class="journal-loading">Загружаем запись…</div>
    <form v-else @submit.prevent="submitEntry">
      <div class="rating-section">
        <h3 id="mood-label"><AppIcon name="heart" :size="26" /><span>Настроение<span class="required-mark rating-required-mark" aria-hidden="true">*</span><span class="visually-hidden"> (обязательное поле)</span></span></h3>
        <div class="rating-grid" role="group" aria-labelledby="mood-label">
          <button
            v-for="item in moods"
            :key="item.value"
            type="button"
            class="rating-option"
            :class="[`rating-level-${item.value}`, { selected: mood === item.value }]"
            :aria-pressed="mood === item.value"
            @click="mood = item.value"
          >
            <PixelMoodIcon :name="item.sprite" :size="48" />
            <span class="rating-label">{{ item.label }}</span>
          </button>
        </div>
      </div>

      <div class="rating-section">
        <h3 id="physical-label"><AppIcon name="dumbbell" :size="26" /><span>Физическое состояние<span class="required-mark rating-required-mark" aria-hidden="true">*</span><span class="visually-hidden"> (обязательное поле)</span></span></h3>
        <div class="rating-grid" role="group" aria-labelledby="physical-label">
          <button
            v-for="item in conditions"
            :key="item.value"
            type="button"
            class="rating-option"
            :class="[`rating-level-${item.value}`, { selected: physicalState === item.value }]"
            :aria-pressed="physicalState === item.value"
            @click="physicalState = item.value"
          >
            <PixelMoodIcon :name="item.sprite" :size="48" />
            <span class="rating-label">{{ item.label }}</span>
          </button>
        </div>
      </div>

      <div class="comment-section">
        <label for="daily-comment"><AppIcon name="comment" :size="22" /><span class="comment-label-text">Комментарий</span></label>
        <textarea
          id="daily-comment"
          v-model="comment"
          rows="3"
          maxlength="3000"
          placeholder="Что хочется отметить сегодня?"
        ></textarea>
        <div class="field-hint">{{ comment.length }} / 3000</div>
      </div>

      <p v-if="error" class="journal-alert journal-alert-error" role="alert">{{ error }}</p>
      <p v-if="success" class="journal-alert journal-alert-success" role="status">{{ success }}</p>

      <button class="primary-button" type="submit" :disabled="saving || mood === null || physicalState === null">
        <AppIcon name="save" :size="24" />
        {{ saving ? 'Сохраняем…' : (hasEntry ? 'Сохранить изменения' : 'Сохранить запись') }}
      </button>
    </form>
  </section>
</template>
