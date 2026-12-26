<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { ApiError } from '@/api/client'
import { getJournalEntries, type JournalEntry } from '@/api/journal'

const entries = ref<JournalEntry[]>([])
const loading = ref(true)
const error = ref('')
const limit = ref(100)
const dateFrom = ref('')
const dateTo = ref('')

const moodLabels: Record<number, string> = {
  1: 'Очень плохо', 2: 'Скорее плохо', 3: 'Хорошо', 4: 'Отлично',
}
const stateLabels: Record<number, string> = {
  1: 'Очень плохо', 2: 'Скорее плохо', 3: 'Хорошо', 4: 'Отлично',
}
const moodSymbols: Record<number, string> = { 1: '☹', 2: '◔', 3: '☺', 4: '✦' }
const stateSymbols: Record<number, string> = { 1: '▧', 2: '▥', 3: '↗', 4: '⚡' }

function formatDate(value: string): string {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric', weekday: 'long',
  }).format(new Date(`${value}T12:00:00`))
}

async function loadEntries(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    entries.value = await getJournalEntries({
      from: dateFrom.value || undefined,
      to: dateTo.value || undefined,
      limit: limit.value,
    })
  } catch (cause) {
    entries.value = []
    error.value = cause instanceof ApiError ? cause.message : 'Не удалось загрузить историю.'
  } finally {
    loading.value = false
  }
}

function clearFilters(): void {
  dateFrom.value = ''
  dateTo.value = ''
  void loadEntries()
}

onMounted(loadEntries)
</script>

<template>
  <section class="history-page">
    <header class="history-page-header">
      <div>
        <p class="eyebrow">ТВОИ НАБЛЮДЕНИЯ</p>
        <h1>История записей</h1>
        <p class="history-page-description">Все сохранённые отметки в хронологическом порядке. Отсутствие записи — просто день без данных.</p>
      </div>
      <div class="history-header-orbit" aria-hidden="true">▦</div>
    </header>

    <form class="history-filters" @submit.prevent="loadEntries">
      <label>
        <span>С даты</span>
        <input v-model="dateFrom" type="date" />
      </label>
      <label>
        <span>По дату</span>
        <input v-model="dateTo" type="date" />
      </label>
      <button class="secondary-button" type="submit" :disabled="loading">Показать</button>
      <button class="history-clear-button" type="button" :disabled="loading || (!dateFrom && !dateTo)" @click="clearFilters">Сбросить</button>
    </form>

    <div class="history-toolbar">
      <div>
        <strong>{{ entries.length }}</strong>
        <span>{{ entries.length === 1 ? ' запись' : ' записей' }} загружено</span>
      </div>
      <button class="secondary-button history-refresh" type="button" :disabled="loading" @click="loadEntries">
        {{ loading ? 'Обновляем…' : 'Обновить' }}
      </button>
    </div>

    <p v-if="error" class="journal-alert journal-alert-error" role="alert">{{ error }}</p>
    <div v-if="loading" class="history-state">Загружаем историю…</div>
    <div v-else-if="entries.length" class="history-list">
      <article v-for="entry in entries" :key="entry.id" class="history-entry-card">
        <div class="history-entry-date">
          <span class="history-date-mark">{{ formatDate(entry.entry_date).slice(0, 2) }}</span>
          <div>
            <h2>{{ formatDate(entry.entry_date) }}</h2>
            <span>{{ entry.comment ? 'Есть комментарий' : 'Без комментария' }}</span>
          </div>
        </div>
        <div class="history-entry-ratings">
          <div class="history-rating">
            <span class="history-rating-symbol">{{ moodSymbols[entry.mood] }}</span>
            <div><small>Настроение</small><strong>{{ moodLabels[entry.mood] }}</strong></div>
          </div>
          <div class="history-rating">
            <span class="history-rating-symbol physical">{{ stateSymbols[entry.physical_state] }}</span>
            <div><small>Физическое состояние</small><strong>{{ stateLabels[entry.physical_state] }}</strong></div>
          </div>
        </div>
        <p v-if="entry.comment" class="history-entry-comment">{{ entry.comment }}</p>
        <RouterLink class="history-edit-link" :to="`/journal/${entry.entry_date}`">Открыть и редактировать <span>→</span></RouterLink>
      </article>
      <p v-if="entries.length >= limit" class="history-limit-note">Показаны последние {{ limit }} записей. Уточни период, чтобы найти более ранние.</p>
    </div>
    <div v-else class="history-empty-state">
      <span class="history-empty-icon">✧</span>
      <h2>Записей пока нет</h2>
      <p>Когда сохранишь первую ежедневную отметку, она появится здесь.</p>
      <RouterLink to="/" class="history-empty-link">Добавить первую запись</RouterLink>
    </div>
  </section>
</template>
