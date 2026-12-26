<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ApiError } from '@/api/client'
import {
  downloadJournalExport,
  getAnalyticsSummary,
  type AnalyticsPreset,
  type AnalyticsSummary,
  type ExportFormat,
} from '@/api/analytics'
import RatingTimeline from '@/components/analytics/RatingTimeline.vue'
import AppIcon from '@/components/AppIcon.vue'
import InfoHint from '@/components/InfoHint.vue'

const summary = ref<AnalyticsSummary | null>(null)
const activePreset = ref<AnalyticsPreset>('30d')
const dateFrom = ref('')
const dateTo = ref('')
const loading = ref(true)
const exporting = ref<ExportFormat | null>(null)
const error = ref('')
const exportError = ref('')

const presets: { value: Exclude<AnalyticsPreset, 'custom'>; label: string }[] = [
  { value: '7d', label: '7 дней' },
  { value: '30d', label: '30 дней' },
  { value: '90d', label: '90 дней' },
  { value: 'all', label: 'Всё время' },
]

const moodDistribution = computed(() => summary.value?.mood_distribution ?? [])
const physicalDistribution = computed(() => summary.value?.physical_state_distribution ?? [])
const maxDistribution = computed(() => Math.max(
  1,
  ...moodDistribution.value.map((item) => item.count),
  ...physicalDistribution.value.map((item) => item.count),
))

function formatDate(value: string): string {
  const [year, month, day] = value.split('-').map(Number)
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric',
  }).format(new Date(year, month - 1, day, 12))
}

function averageLabel(value: number | null): string {
  return value === null ? '—' : value.toFixed(2).replace('.', ',')
}

async function loadPreset(preset: Exclude<AnalyticsPreset, 'custom'>): Promise<void> {
  activePreset.value = preset
  await loadSummary({ preset })
}

async function applyCustomPeriod(): Promise<void> {
  if (!dateFrom.value || !dateTo.value) {
    error.value = 'Укажи обе даты периода.'
    return
  }
  activePreset.value = 'custom'
  await loadSummary({ preset: 'custom', from: dateFrom.value, to: dateTo.value })
}

async function loadSummary(filters: { preset: AnalyticsPreset; from?: string; to?: string }): Promise<void> {
  loading.value = true
  error.value = ''
  exportError.value = ''
  try {
    const result = await getAnalyticsSummary(filters)
    summary.value = result
    dateFrom.value = result.period_start
    dateTo.value = result.period_end
  } catch (cause) {
    summary.value = null
    error.value = cause instanceof ApiError ? cause.message : 'Не удалось загрузить аналитику.'
  } finally {
    loading.value = false
  }
}

async function exportData(format: ExportFormat): Promise<void> {
  if (!summary.value || loading.value || exporting.value) return
  exporting.value = format
  exportError.value = ''
  try {
    await downloadJournalExport(format, {
      from: summary.value.period_start,
      to: summary.value.period_end,
    })
  } catch (cause) {
    exportError.value = cause instanceof ApiError ? cause.message : 'Не удалось подготовить файл.'
  } finally {
    exporting.value = null
  }
}

onMounted(() => loadPreset('30d'))
</script>

<template>
  <section class="analytics-page">
    <section class="analytics-toolbar" aria-label="Период аналитики">
      <div class="analytics-preset-list">
        <button
          v-for="preset in presets"
          :key="preset.value"
          type="button"
          class="analytics-preset-button"
          :class="{ selected: activePreset === preset.value }"
          :aria-pressed="activePreset === preset.value"
          :disabled="loading"
          @click="loadPreset(preset.value)"
        >
          {{ preset.label }}
        </button>
      </div>
      <form class="analytics-custom-period" @submit.prevent="applyCustomPeriod">
        <label>
          <span>С даты <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model="dateFrom" type="date" required :disabled="loading" />
        </label>
        <label>
          <span>По дату <span class="required-mark" aria-hidden="true">*</span></span>
          <input v-model="dateTo" type="date" required :disabled="loading" />
        </label>
        <button class="secondary-button" type="submit" :disabled="loading">Применить</button>
      </form>
    </section>

    <p v-if="error" class="journal-alert journal-alert-error" role="alert">{{ error }}</p>

    <div v-if="loading && !summary" class="analytics-state" role="status">Собираем статистику…</div>
    <div v-else-if="summary" class="analytics-results" :class="{ 'is-refreshing': loading }" :aria-busy="loading">
      <div class="analytics-period-caption">
        <span>Период: <strong>{{ formatDate(summary.period_start) }} — {{ formatDate(summary.period_end) }}</strong></span>
        <span v-if="loading" class="period-update-status" role="status">Обновляем период…</span>
        <span v-else>Часовой пояс: {{ summary.timezone }}</span>
      </div>

      <section class="analytics-kpi-grid" aria-label="Ключевые показатели">
        <article class="analytics-kpi-card">
          <span class="analytics-kpi-icon"><AppIcon name="calendar" :size="27" /></span>
          <div>
            <span class="analytics-kpi-label">Записей за период</span>
            <strong>{{ summary.entries_count }}</strong>
          </div>
        </article>
        <article class="analytics-kpi-card mood-kpi">
          <span class="analytics-kpi-icon"><AppIcon name="mood-3" :size="27" /></span>
          <div>
            <div class="heading-with-hint analytics-kpi-label"><span>Средняя оценка настроения</span><InfoHint label="Средняя оценка настроения" text="Среднее по сохранённым отметкам по шкале от 1 до 4, не медицинская оценка. Пропущенные дни не учитываются." /></div>
            <strong>{{ averageLabel(summary.mood_average) }}<small v-if="summary.mood_average !== null"> / 4</small></strong>
          </div>
        </article>
        <article class="analytics-kpi-card physical-kpi">
          <span class="analytics-kpi-icon"><AppIcon name="physical-3" :size="27" /></span>
          <div>
            <div class="heading-with-hint analytics-kpi-label"><span>Средняя оценка состояния</span><InfoHint label="Средняя оценка состояния" text="Среднее по сохранённым отметкам по шкале от 1 до 4, не медицинская оценка. Пропущенные дни не учитываются." /></div>
            <strong>{{ averageLabel(summary.physical_state_average) }}<small v-if="summary.physical_state_average !== null"> / 4</small></strong>
          </div>
        </article>
      </section>

      <div :key="summary.period_start + '-' + summary.period_end" class="analytics-chart-grid period-swap">
        <RatingTimeline
          title="Настроение"
          description="Оценка настроения по сохранённым датам"
          :points="summary.points"
          field="mood"
          :period-start="summary.period_start"
          :period-end="summary.period_end"
        />
        <RatingTimeline
          title="Физическое состояние"
          description="Субъективная оценка физического самочувствия"
          :points="summary.points"
          field="physical_state"
          :period-start="summary.period_start"
          :period-end="summary.period_end"
        />
      </div>

      <section class="analytics-card analytics-distribution-card">
        <div class="analytics-card-heading">
          <div class="heading-with-hint">
            <h2>Распределение оценок</h2>
            <InfoHint label="Распределение оценок" text="Сколько раз выбирался каждый уровень по каждому показателю." />
          </div>
        </div>
        <div class="analytics-distribution-grid">
          <div class="analytics-distribution-group">
            <h3>Настроение</h3>
            <div v-for="item in moodDistribution" :key="`mood-${item.rating}`" class="analytics-distribution-row">
              <span class="analytics-rating-number">{{ item.rating }}</span>
              <span class="analytics-distribution-label">{{ item.label }}</span>
              <span class="analytics-bar-track"><span :style="{ width: `${item.count / maxDistribution * 100}%` }"></span></span>
              <strong>{{ item.count }}</strong>
            </div>
          </div>
          <div class="analytics-distribution-group">
            <h3>Физическое состояние</h3>
            <div v-for="item in physicalDistribution" :key="`physical-${item.rating}`" class="analytics-distribution-row physical-bars">
              <span class="analytics-rating-number">{{ item.rating }}</span>
              <span class="analytics-distribution-label">{{ item.label }}</span>
              <span class="analytics-bar-track"><span :style="{ width: `${item.count / maxDistribution * 100}%` }"></span></span>
              <strong>{{ item.count }}</strong>
            </div>
          </div>
        </div>
      </section>

      <section class="analytics-export-card">
        <div class="heading-with-hint analytics-export-heading">
          <AppIcon name="download" :size="24" />
          <h2>Выгрузить записи</h2>
          <InfoHint label="Выгрузка записей" text="Экспортируется только дневник за выбранный период. Профиль и данные аккаунта в файл не попадают." />
        </div>
        <div class="analytics-export-actions">
          <button class="secondary-button" type="button" :disabled="loading || !!exporting" @click="exportData('csv')">
            {{ exporting === 'csv' ? 'Готовим CSV…' : 'Скачать CSV' }}
          </button>
          <button class="secondary-button" type="button" :disabled="loading || !!exporting" @click="exportData('json')">
            {{ exporting === 'json' ? 'Готовим JSON…' : 'Скачать JSON' }}
          </button>
        </div>
        <p v-if="exportError" class="journal-alert journal-alert-error" role="alert">{{ exportError }}</p>
      </section>
    </div>
  </section>
</template>
