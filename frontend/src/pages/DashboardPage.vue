<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import JournalForm from '@/components/journal/JournalForm.vue'
import AppIcon from '@/components/AppIcon.vue'
import InfoHint from '@/components/InfoHint.vue'
import DashboardDetailLink from '@/components/DashboardDetailLink.vue'
import PixelMoodIcon from '@/components/PixelMoodIcon.vue'
import { getAnalyticsSummary, type AnalyticsSummary } from '@/api/analytics'
import { getJournalEntries, type JournalEntry } from '@/api/journal'
import { getWeightRecords, type WeightRecord } from '@/api/profile'
import { getReports, type AIReportSummary } from '@/api/reports'

const entries = ref<JournalEntry[]>([])
const summary = ref<AnalyticsSummary | null>(null)
const weights = ref<WeightRecord[]>([])
const latestReport = ref<AIReportSummary | null>(null)
const overviewLoading = ref(true)

const reportState = ref<'loading' | 'ready' | 'empty' | 'error'>('loading')

const latestWeight = computed(() => weights.value[0] ?? null)
const weightSpark = computed(() => {
  const values = weights.value.slice(0, 7).reverse().map((item) => Number(item.weight_kg)).filter(Number.isFinite)
  if (values.length < 2) return null
  const min = Math.min(...values)
  const max = Math.max(...values)
  const padding = Math.max(0.1, (max - min) * 0.1)
  const lower = min - padding
  const upper = max + padding
  const points = values.map((value, index) => ({
    x: 8 + (index / (values.length - 1)) * 304,
    y: 62 - ((value - lower) / (upper - lower)) * 54,
    value,
  }))
  const line = points.map(({ x, y }) => `${x},${y}`).join(' ')
  return { points, line, area: `8,66 ${line} 312,66` }
})
const averageMood = computed(() => summary.value?.mood_average == null ? '—' : summary.value.mood_average.toFixed(1).replace('.', ','))
const averagePhysical = computed(() => summary.value?.physical_state_average == null ? '—' : summary.value.physical_state_average.toFixed(1).replace('.', ','))

const moodMeta: Record<number, { icon: string; label: string; tone: string }> = {
  1: { icon: 'mood-1', label: 'Плохое настроение', tone: 'mood-low' },
  2: { icon: 'mood-2', label: 'Нормальное настроение', tone: 'mood-mid' },
  3: { icon: 'mood-3', label: 'Хорошее настроение', tone: 'mood-good' },
  4: { icon: 'mood-4', label: 'Отличное настроение', tone: 'mood-best' },
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })
    .format(new Date(`${value}T12:00:00`)).replace(/\sг\.$/u, '')
}

function formatMeasurementDate(value: string): string {
  return new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

function formatWeight(value: string | number): string {
  return new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 1, maximumFractionDigits: 2 }).format(Number(value))
}

async function loadOverview(): Promise<void> {
  overviewLoading.value = true
  reportState.value = 'loading'
  const results = await Promise.allSettled([
    getJournalEntries({ limit: 3 }),
    getAnalyticsSummary({ preset: '7d' }),
    getWeightRecords(),
    getReports(),
  ] as const)
  if (results[0].status === 'fulfilled') entries.value = results[0].value.slice(0, 3)
  if (results[1].status === 'fulfilled') summary.value = results[1].value
  if (results[2].status === 'fulfilled') weights.value = results[2].value
  if (results[3].status === 'fulfilled') {
    latestReport.value = results[3].value[0] ?? null
    reportState.value = latestReport.value ? 'ready' : 'empty'
  } else {
    latestReport.value = null
    reportState.value = 'error'
  }
  overviewLoading.value = false
}

async function refreshAfterSave(): Promise<void> {
  await loadOverview()
}

onMounted(loadOverview)
</script>

<template>
  <section class="dashboard-page">
    <div class="dashboard-layout">
      <div class="dashboard-main-column">
        <JournalForm @saved="refreshAfterSave" />

        <section class="dashboard-recent-card app-card">
          <div class="dashboard-card-heading">
            <div class="dashboard-heading-icon icon-blue"><AppIcon name="clipboard" :size="24" /></div>
            <div>
              <h2>Последние записи</h2>
              
            </div>
            <DashboardDetailLink to="/history" label="Открыть всю историю" />
          </div>

          <div v-if="overviewLoading" class="dashboard-card-state">Загружаем записи…</div>
          <div v-else-if="entries.length" class="dashboard-recent-list">
            <RouterLink v-for="entry in entries" :key="entry.id" :to="`/journal/${entry.entry_date}`" class="dashboard-recent-item">
              <span class="dashboard-recent-date">{{ formatDate(entry.entry_date) }}</span>
              <span class="dashboard-recent-mood" :title="moodMeta[entry.mood]?.label">
                <PixelMoodIcon :name="moodMeta[entry.mood]?.icon ?? 'mood-1'" :size="32" />
                <PixelMoodIcon :name="`physical-${entry.physical_state}`" :size="32" :label="`Физическое состояние: ${entry.physical_state}/4`" />
              </span>
              <span class="dashboard-recent-copy">
                <strong>{{ moodMeta[entry.mood]?.label ?? 'Настроение отмечено' }}</strong>
                <small>{{ entry.comment || 'Без комментария' }}</small>
              </span>
              <span class="dashboard-recent-arrow">›</span>
            </RouterLink>
          </div>
          <div v-else class="dashboard-card-state">Пока нет записей. Сохрани первую отметку — она появится здесь.</div>
        </section>
      </div>

      <aside class="dashboard-side-column">
        <section class="dashboard-stats-card app-card">
          <div class="dashboard-card-heading compact-heading">
            <div class="dashboard-heading-icon icon-teal"><AppIcon name="analytics" :size="24" /></div>
            <div>
              <div class="heading-with-hint"><h2>Краткая статистика</h2><InfoHint label="Краткая статистика" text="Средние значения по сохранённым отметкам за последние 7 дней. Это описательная статистика, а не медицинская оценка." /></div>
              <p>За последние 7 дней</p>
            </div>
            <DashboardDetailLink to="/analytics" label="Открыть аналитику" />
          </div>
          <div class="dashboard-mini-stats">
            <div class="dashboard-mini-stat stat-mint">
              <span class="mini-stat-symbol"><AppIcon name="mood-3" :size="25" /></span>
              <strong>{{ averageMood }}<span v-if="summary?.mood_average != null">/4</span></strong>
              <small>Настроение</small>
            </div>
            <div class="dashboard-mini-stat stat-blue">
              <span class="mini-stat-symbol"><AppIcon name="physical-3" :size="25" /></span>
              <strong>{{ averagePhysical }}<span v-if="summary?.physical_state_average != null">/4</span></strong>
              <small>Самочувствие</small>
            </div>
            <div class="dashboard-mini-stat stat-lilac">
              <span class="mini-stat-symbol"><AppIcon name="calendar" :size="25" /></span>
              <strong>{{ summary?.entries_count ?? '—' }}</strong>
              <small>Записей</small>
            </div>
          </div>
          <p v-if="summary && summary.entries_count === 0" class="dashboard-stat-note">Пока недостаточно записей для сводки.</p>
        </section>

        <section class="dashboard-weight-card app-card">
          <div class="dashboard-card-heading compact-heading">
            <div class="dashboard-heading-icon icon-sky"><AppIcon name="weight" :size="24" /></div>
            <div><h2>Мой вес</h2><p>Последнее измерение</p></div>
            <DashboardDetailLink to="/profile" label="Открыть профиль и историю веса" />
          </div>
          <div class="dashboard-weight-value">
            <strong>{{ latestWeight ? formatWeight(latestWeight.weight_kg) : '—' }}</strong>
            <span>кг</span>
          </div>
          <p class="dashboard-weight-date">{{ latestWeight ? formatMeasurementDate(latestWeight.measured_at) : 'Добавь первое измерение в профиле' }}</p>
          <svg v-if="weightSpark" class="dashboard-weight-sparkline" viewBox="0 0 320 72" preserveAspectRatio="none" aria-label="Динамика последних измерений веса" role="img">
            <path d="M8 8H312 M8 35H312 M8 66H312" fill="none" stroke="#d6e3d3" stroke-width="1" vector-effect="non-scaling-stroke" />
            <polygon :points="weightSpark.area" fill="#c9e6d3" opacity=".65" />
            <polyline :points="weightSpark.line" fill="none" stroke="#377c53" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linecap="square" stroke-linejoin="miter" />
            <rect v-for="(point, index) in weightSpark.points" :key="index" :x="point.x - 2.5" :y="point.y - 2.5" width="5" height="5" fill="#3f865f" stroke="#faf8f1" stroke-width="1" vector-effect="non-scaling-stroke">
              <title>{{ formatWeight(point.value) }} кг</title>
            </rect>
          </svg>
        </section>

        <section class="dashboard-ai-card app-card">
          <div class="dashboard-card-heading compact-heading">
            <div class="dashboard-heading-icon icon-violet"><AppIcon name="robot" :size="25" /></div>
            <div><h2>AI-отчёт</h2></div>
            <span class="report-status" :class="`is-${reportState}`" role="status">
              <span class="status-dot"></span>
              {{ reportState === 'ready' ? 'Готов' : reportState === 'empty' ? 'Нет отчётов' : reportState === 'loading' ? 'Загрузка…' : 'Ошибка загрузки' }}
            </span>
            <DashboardDetailLink to="/reports" label="Перейти к отчётам" />
          </div>
          <div v-if="reportState === 'ready' && latestReport" class="dashboard-report-summary">
            <small>Период:</small>
            <strong>{{ formatDate(latestReport.period_start) }} — {{ formatDate(latestReport.period_end) }}</strong>
          </div>
        </section>
      </aside>
    </div>
  </section>
</template>
