<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ApiError } from '@/api/client'
import AppIcon from '@/components/AppIcon.vue'
import InfoHint from '@/components/InfoHint.vue'
import {
  deleteReport,
  generateReport,
  getAIStatus,
  getReport,
  getReports,
  type AIReport,
  type AIReportSummary,
  type AIStatus,
  type ReportPreset,
} from '@/api/reports'

const status = ref<AIStatus | null>(null)
const reports = ref<AIReportSummary[]>([])
const selectedReport = ref<AIReport | null>(null)
const preset = ref<ReportPreset>('30d')
const dateFrom = ref('')
const dateTo = ref('')
const consent = ref(false)
const loading = ref(true)
const generating = ref(false)
const selecting = ref(false)
const deleting = ref(false)
const error = ref('')
const success = ref('')

const presets: { value: Exclude<ReportPreset, 'custom'>; label: string }[] = [
  { value: '7d', label: '7 дней' },
  { value: '30d', label: '30 дней' },
  { value: '90d', label: '90 дней' },
  { value: 'all', label: 'Всё время' },
]

const canGenerate = computed(() => Boolean(status.value?.configured && consent.value && !generating.value && !selecting.value && !deleting.value))

function formatDate(value: string): string {
  const [year, month, day] = value.slice(0, 10).split('-').map(Number)
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric',
  }).format(new Date(year, month - 1, day, 12))
}

function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat('ru-RU', {
    dateStyle: 'medium', timeStyle: 'short',
  }).format(new Date(value))
}

function errorMessage(cause: unknown, fallback: string): string {
  return cause instanceof ApiError ? cause.message : fallback
}

async function loadPage(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const [statusResult, reportResult] = await Promise.all([getAIStatus(), getReports()])
    status.value = statusResult
    reports.value = reportResult
  } catch (cause) {
    error.value = errorMessage(cause, 'Не удалось загрузить раздел отчётов.')
  } finally {
    loading.value = false
  }
}

async function selectReport(reportId: string): Promise<void> {
  if (selecting.value || deleting.value || selectedReport.value?.id === reportId) return
  selecting.value = true
  error.value = ''
  try {
    selectedReport.value = await getReport(reportId)
  } catch (cause) {
    error.value = errorMessage(cause, 'Не удалось загрузить отчёт.')
  } finally {
    selecting.value = false
  }
}

function selectPreset(value: ReportPreset): void {
  preset.value = value
  consent.value = false
  success.value = ''
  error.value = ''
}

async function generate(): Promise<void> {
  if (generating.value || selecting.value || deleting.value) return
  error.value = ''
  success.value = ''
  if (!status.value?.configured) {
    error.value = 'AI API не настроен на сервере.'
    return
  }
  if (!consent.value) {
    error.value = 'Для генерации необходимо подтвердить передачу данных.'
    return
  }
  if (preset.value === 'custom') {
    if (!dateFrom.value || !dateTo.value) {
      error.value = 'Укажи обе даты произвольного периода.'
      return
    }
    if (dateFrom.value > dateTo.value) {
      error.value = 'Начало периода не может быть позже его окончания.'
      return
    }
  }

  generating.value = true
  try {
    const filters = preset.value === 'custom'
      ? { preset: 'custom' as const, date_from: dateFrom.value, date_to: dateTo.value }
      : { preset: preset.value }
    const created = await generateReport(filters)
    selectedReport.value = created
    reports.value = [created, ...reports.value.filter((item) => item.id !== created.id)]
    consent.value = false
    success.value = 'Отчёт создан и сохранён. Его можно открыть в истории ниже.'
  } catch (cause) {
    error.value = errorMessage(cause, 'Не удалось сформировать отчёт.')
  } finally {
    generating.value = false
  }
}

async function removeSelectedReport(): Promise<void> {
  const report = selectedReport.value
  if (!report || deleting.value) return
  if (!window.confirm('Удалить этот отчёт? Это действие нельзя отменить.')) return

  deleting.value = true
  error.value = ''
  try {
    await deleteReport(report.id)
    reports.value = reports.value.filter((item) => item.id !== report.id)
    selectedReport.value = null
    success.value = 'Отчёт удалён.'
  } catch (cause) {
    error.value = errorMessage(cause, 'Не удалось удалить отчёт.')
  } finally {
    deleting.value = false
  }
}

onMounted(loadPage)
</script>

<template>
  <section class="reports-page">
    <div v-if="error" class="journal-alert journal-alert-error" role="alert">{{ error }}</div>
    <div v-if="success" class="journal-alert journal-alert-success" role="status">{{ success }}</div>

    <div v-if="loading" class="reports-state">Загружаем настройки и историю отчётов…</div>
    <template v-else>
      <section v-if="!status?.configured" class="reports-config-note">
        <div class="reports-note-icon"><AppIcon name="brain" :size="30" /></div>
        <div>
          <h2>AI API пока не настроен</h2>
          <p>
            Для включения генерации администратору нужно задать <code>AI_API_KEY</code> и <code>AI_MODEL</code>
            в файле <code>.env</code>, затем пересоздать backend-контейнер. Ключ хранится только на сервере.
          </p>
        </div>
      </section>

      <section class="reports-generator-card">
        <div class="reports-card-heading">
          <div class="reports-card-icon"><AppIcon name="robot" :size="30" /></div>
          <div>
            <h2>Новый отчёт</h2>
          </div>
        </div>

        <div class="reports-period-section">
          <span class="reports-field-label" id="report-period-label">Период анализа <span class="required-mark" aria-hidden="true">*</span><span class="visually-hidden"> (обязательное поле)</span></span>
          <div class="analytics-preset-list" role="group" aria-labelledby="report-period-label">
            <button
              v-for="item in presets"
              :key="item.value"
              type="button"
              class="analytics-preset-button"
              :class="{ selected: preset === item.value }"
              :aria-pressed="preset === item.value"
              :disabled="generating"
              @click="selectPreset(item.value)"
            >
              {{ item.label }}
            </button>
            <button
              type="button"
              class="analytics-preset-button"
              :class="{ selected: preset === 'custom' }"
              :aria-pressed="preset === 'custom'"
              :disabled="generating"
              @click="selectPreset('custom')"
            >
              Свой период
            </button>
          </div>

          <div v-if="preset === 'custom'" class="reports-custom-period period-swap">
            <label>
              <span>С даты <span class="required-mark" aria-hidden="true">*</span></span>
              <input v-model="dateFrom" type="date" required :disabled="generating" @input="consent = false" />
            </label>
            <label>
              <span>По дату <span class="required-mark" aria-hidden="true">*</span></span>
              <input v-model="dateTo" type="date" required :disabled="generating" @input="consent = false" />
            </label>
          </div>
        </div>

        <div class="reports-data-disclosure">
          <div class="heading-with-hint">
            <strong>Передача данных</strong>
            <InfoHint label="Передача данных" text="Данные передаются AI-провайдеру, указанному в конфигурации сервера. Обработка и хранение определяются его правилами. Генерация начинается только по твоему запросу." />
          </div>
          <p>Внешнему AI-провайдеру передаются даты, оценки настроения и самочувствия, комментарии за выбранный период. Email аккаунта, поля профиля, вес и ID аккаунта не отправляются.</p>
          <label class="reports-consent">
            <input v-model="consent" type="checkbox" required :disabled="generating || !status?.configured" />
            <span>Согласен на их передачу и обработку внешним AI-провайдером для отчёта. <span class="required-mark" aria-hidden="true">*</span></span>
          </label>
        </div>

        <button
          class="primary-button reports-generate-button"
          type="button"
          :disabled="!canGenerate"
          @click="generate"
        >
          <AppIcon name="sparkle" :size="20" />
          {{ generating ? 'Формируем отчёт…' : 'Сформировать отчёт' }}
        </button>
      </section>

      <section class="reports-history-section">
        <div class="reports-section-heading">
          <div>
            <p class="eyebrow">СОХРАНЁННЫЕ РЕЗУЛЬТАТЫ</p>
            <h2>История отчётов</h2>
          </div>
          <span class="reports-count">{{ reports.length }}</span>
        </div>

        <div v-if="reports.length === 0" class="reports-empty-state">
          <div class="reports-empty-icon"><AppIcon name="reports" :size="30" /></div>
          <h3>Пока нет отчётов</h3>
          <p>После первой генерации результат появится здесь и останется доступным для просмотра.</p>
        </div>

        <div v-else class="reports-history-layout">
          <div class="reports-list" aria-label="Список отчётов">
            <button
              v-for="item in reports"
              :key="item.id"
              type="button"
              class="reports-list-item"
              :class="{ selected: selectedReport?.id === item.id }"
              :aria-pressed="selectedReport?.id === item.id"
              :disabled="selecting || deleting || generating"
              @click="selectReport(item.id)"
            >
              <span class="reports-list-mark"><AppIcon name="sparkle" :size="23" /></span>
              <span class="reports-list-copy">
                <strong>{{ formatDate(item.period_start) }} — {{ formatDate(item.period_end) }}</strong>
                <small>{{ formatDateTime(item.created_at) }} · {{ item.entries_count }} записей</small>
              </span>
              <span class="reports-list-arrow">›</span>
            </button>
          </div>

          <article v-if="selectedReport" :key="selectedReport.id" class="reports-viewer period-swap" :class="{ 'is-refreshing': selecting }" :aria-busy="selecting">
            <p v-if="selecting" class="period-update-status" role="status">Загружаем отчёт…</p>
            <header class="reports-viewer-header">
              <div>
                <p class="eyebrow">ОТЧЁТ ЗА {{ formatDate(selectedReport.period_start) }} — {{ formatDate(selectedReport.period_end) }}</p>
                <h2>{{ selectedReport.content.title }}</h2>
                <p class="reports-viewer-meta">
                  Создан {{ formatDateTime(selectedReport.created_at) }} · {{ selectedReport.entries_count }} записей · {{ selectedReport.model }}
                </p>
              </div>
              <button class="reports-delete-button" type="button" title="Удалить отчёт" :disabled="deleting || selecting || generating" @click="removeSelectedReport"><AppIcon name="trash" :size="18" /></button>
            </header>

            <section class="reports-content-section">
              <h3>Общий обзор</h3>
              <p>{{ selectedReport.content.overall_summary }}</p>
            </section>

            <section v-if="selectedReport.content.observations.length" class="reports-content-section">
              <h3>Наблюдения</h3>
              <article v-for="(item, index) in selectedReport.content.observations" :key="`${index}-${item.title}`" class="reports-observation">
                <strong>{{ item.title }}</strong>
                <p>{{ item.description }}</p>
              </article>
            </section>

            <section v-if="selectedReport.content.watch_points.length" class="reports-content-section">
              <h3>На что можно обратить внимание</h3>
              <ul><li v-for="(item, index) in selectedReport.content.watch_points" :key="index">{{ item }}</li></ul>
            </section>

            <section v-if="selectedReport.content.specialist_discussion.length" class="reports-content-section">
              <h3>Что можно обсудить со специалистом</h3>
              <ul><li v-for="(item, index) in selectedReport.content.specialist_discussion" :key="index">{{ item }}</li></ul>
            </section>

            <section class="reports-limitations">
              <strong>Ограничения отчёта</strong>
              <p>{{ selectedReport.content.limitations }}</p>
              <p class="reports-static-disclaimer">AI-отчёт не является медицинским заключением или диагнозом. Он может содержать неточности.</p>
            </section>
          </article>
          <div v-else-if="selecting" class="reports-viewer reports-state">Загружаем отчёт…</div>
          <div v-else class="reports-viewer reports-viewer-empty">Выбери отчёт в списке, чтобы посмотреть его содержимое.</div>
        </div>
      </section>
    </template>
  </section>
</template>
