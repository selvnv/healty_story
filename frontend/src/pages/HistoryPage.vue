<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { ApiError } from '@/api/client'
import { getJournalEntries, getTodayEntry, type JournalEntry } from '@/api/journal'
import PixelMoodIcon from '@/components/PixelMoodIcon.vue'
import AppIcon from '@/components/AppIcon.vue'
import InfoHint from '@/components/InfoHint.vue'

type CalendarDay = {
  date: string
  day: number
  inMonth: boolean
  hasEntry: boolean
  isToday: boolean
  isFuture: boolean
}

const entries = ref<JournalEntry[]>([])
const loading = ref(true)
const monthLoaded = ref(false)
const error = ref('')
const serverToday = ref('')
const selectedDate = ref('')
const visibleMonth = ref(new Date(new Date().getFullYear(), new Date().getMonth(), 1, 12))

const monthTitle = computed(() => new Intl.DateTimeFormat('ru-RU', { month: 'long', year: 'numeric' }).format(visibleMonth.value))
const visibleMonthKey = computed(() => `${visibleMonth.value.getFullYear()}-${String(visibleMonth.value.getMonth() + 1).padStart(2, '0')}`)
const todayMonthKey = computed(() => serverToday.value.slice(0, 7))
const canGoNext = computed(() => visibleMonthKey.value < todayMonthKey.value)
const entryMap = computed(() => new Map(entries.value.map((entry) => [entry.entry_date, entry])))

const selectedEntry = computed(() => selectedDate.value ? entryMap.value.get(selectedDate.value) ?? null : null)
const selectedDateLabel = computed(() => selectedDate.value ? formatLongDate(selectedDate.value) : 'День не выбран')
const entriesInMonth = computed(() => entries.value.length)

const weekdays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
const moodMeta: Record<number, { icon: string; label: string; tone: string }> = {
  1: { icon: 'mood-1', label: 'Плохо', tone: 'mood-low' },
  2: { icon: 'mood-2', label: 'Так себе', tone: 'mood-mid' },
  3: { icon: 'mood-3', label: 'Хорошо', tone: 'mood-good' },
  4: { icon: 'mood-4', label: 'Отлично', tone: 'mood-best' },
}
const stateMeta: Record<number, { icon: string; label: string }> = {
  1: { icon: 'physical-1', label: 'Плохо' },
  2: { icon: 'physical-2', label: 'Слабо' },
  3: { icon: 'physical-3', label: 'Хорошо' },
  4: { icon: 'physical-4', label: 'Отлично' },
}

function dateKey(year: number, month: number, day: number): string {
  return `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
}

function formatLongDate(value: string): string {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric', weekday: 'long',
  }).format(new Date(`${value}T12:00:00`))
}

const calendarDays = computed<Array<CalendarDay | null>>(() => {
  const year = visibleMonth.value.getFullYear()
  const month = visibleMonth.value.getMonth()
  const firstWeekday = (new Date(year, month, 1, 12).getDay() + 6) % 7
  const daysInMonth = new Date(year, month + 1, 0, 12).getDate()
  const cellCount = 42 // Six calendar rows keep the layout stable when switching months.
  const days: Array<CalendarDay | null> = []

  for (let index = 0; index < cellCount; index += 1) {
    const day = index - firstWeekday + 1
    if (day < 1 || day > daysInMonth) {
      days.push(null)
      continue
    }
    const date = dateKey(year, month, day)
    days.push({
      date,
      day,
      inMonth: true,
      hasEntry: entryMap.value.has(date),
      isToday: date === serverToday.value,
      isFuture: Boolean(serverToday.value && date > serverToday.value),
    })
  }
  return days
})

async function loadMonth(target = visibleMonth.value, selection = selectedDate.value): Promise<void> {
  loading.value = true
  error.value = ''
  const year = target.getFullYear()
  const month = target.getMonth()
  const from = dateKey(year, month, 1)
  const to = dateKey(year, month, new Date(year, month + 1, 0, 12).getDate())
  try {
    const nextEntries = await getJournalEntries({ from, to, limit: 100 })
    // Commit the dates and their records together, not before the request.
    entries.value = nextEntries
    visibleMonth.value = target
    selectedDate.value = selection
    monthLoaded.value = true
  } catch (cause) {
    error.value = cause instanceof ApiError ? cause.message : 'Не удалось загрузить историю.'
  } finally {
    loading.value = false
  }
}

async function initialize(): Promise<void> {
  try {
    const response = await getTodayEntry()
    serverToday.value = response.entry_date
    const [year, month] = response.entry_date.split('-').map(Number)
    visibleMonth.value = new Date(year, month - 1, 1, 12)
    selectedDate.value = response.entry_date
  } catch {
    const now = new Date()
    serverToday.value = dateKey(now.getFullYear(), now.getMonth(), now.getDate())
    visibleMonth.value = new Date(now.getFullYear(), now.getMonth(), 1, 12)
    selectedDate.value = serverToday.value
  }
  await loadMonth()
}

async function changeMonth(offset: number): Promise<void> {
  if (loading.value || (offset > 0 && !canGoNext.value)) return
  const next = new Date(visibleMonth.value.getFullYear(), visibleMonth.value.getMonth() + offset, 1, 12)
  const selection = next.getFullYear() === Number(serverToday.value.slice(0, 4)) && next.getMonth() + 1 === Number(serverToday.value.slice(5, 7))
    ? serverToday.value
    : ''
  await loadMonth(next, selection)
}

function selectDay(day: CalendarDay | null): void {
  if (!day || day.isFuture || loading.value) return
  selectedDate.value = day.date
}

onMounted(initialize)
</script>

<template>
  <section class="history-page">
    <div v-if="error" class="journal-alert journal-alert-error" role="alert">{{ error }}</div>

    <div class="history-calendar-layout">
      <section class="history-calendar-card app-card">
        <div class="history-calendar-toolbar">
          <div class="dashboard-card-heading">
            <div class="dashboard-heading-icon icon-blue"><AppIcon name="calendar" :size="24" /></div>
            <div><div class="heading-with-hint"><h2>Календарь</h2><InfoHint label="Календарь" text="Не обязательно заполнять каждый день. История отражает только сохранённые наблюдения; отсутствие записи не означает плохое состояние." /></div><p v-if="loading" role="status">Загружаем месяц…</p><p v-else-if="monthLoaded">{{ entriesInMonth }} {{ entriesInMonth === 1 ? 'запись' : 'записей' }} в этом месяце</p></div>
          </div>
          <div class="calendar-month-controls">
            <button type="button" class="calendar-arrow" aria-label="Предыдущий месяц" :disabled="loading" @click="changeMonth(-1)"><AppIcon name="chevron-left" :size="18" /></button>
            <strong :key="visibleMonthKey" class="period-swap">{{ monthTitle }}</strong>
            <button type="button" class="calendar-arrow" aria-label="Следующий месяц" :disabled="loading || !canGoNext" @click="changeMonth(1)"><AppIcon name="chevron-right" :size="18" /></button>
          </div>
        </div>

        <div :key="visibleMonthKey" class="calendar-grid period-swap" :class="{ 'is-loading': loading }" :aria-busy="loading">
          <span v-for="day in weekdays" :key="day" class="calendar-weekday">{{ day }}</span>
          <button
            v-for="(day, index) in calendarDays"
            :key="day?.date ?? `blank-${index}`"
            type="button"
            class="calendar-day"
            :class="{
              'has-entry': day?.hasEntry,
              'is-selected': day && selectedDate === day.date,
              'is-today': day?.isToday,
              'is-future': day?.isFuture,
              'is-empty': !day,
            }"
            :disabled="!day || day.isFuture || loading"
            :aria-label="day ? `${formatLongDate(day.date)}${day.hasEntry ? ', есть запись' : ', нет записи'}` : undefined"
            :aria-pressed="day ? selectedDate === day.date : undefined"
            @click="selectDay(day)"
          >
            <span v-if="day">{{ day.day }}</span>
            <i v-if="day?.hasEntry" class="calendar-entry-dot"></i>
          </button>
        </div>

        <div class="calendar-legend">
          <span><i class="legend-dot recorded"></i> Есть запись</span>
          <span><i class="legend-dot today"></i> Сегодня</span>
        </div>
      </section>

      <section class="history-selected-card app-card" :class="{ 'is-refreshing': loading && monthLoaded }" :aria-busy="loading">
        <div class="history-selected-heading">
          <div>
            <p class="eyebrow">ВЫБРАННАЯ ДАТА</p>
            <h2>{{ selectedDateLabel }}</h2>
          </div>
          <span class="selected-date-icon"><AppIcon name="calendar" :size="25" /></span>
        </div>

        <div v-if="!monthLoaded" class="history-state compact-state" role="status">{{ loading ? 'Загружаем записи…' : 'Не удалось загрузить записи.' }}</div>
        <div v-else :key="selectedDate" class="history-selected-content period-swap">
          <template v-if="selectedEntry">
            <div class="selected-entry-ratings">
              <div class="selected-rating mood-rating">
                <span class="selected-rating-icon"><PixelMoodIcon :name="moodMeta[selectedEntry.mood]?.icon ?? 'mood-1'" :size="34" /></span>
                <div><small>Настроение</small><strong>{{ moodMeta[selectedEntry.mood]?.label }}</strong></div>
              </div>
              <div class="selected-rating physical-rating">
                <span class="selected-rating-icon"><PixelMoodIcon :name="stateMeta[selectedEntry.physical_state]?.icon ?? 'physical-1'" :size="34" /></span>
                <div><small>Физическое состояние</small><strong>{{ stateMeta[selectedEntry.physical_state]?.label }}</strong></div>
              </div>
            </div>
            <div v-if="selectedEntry.comment" class="selected-entry-comment">
              <span class="comment-quote">“</span>
              <p>{{ selectedEntry.comment }}</p>
            </div>
            <p v-else class="selected-entry-no-comment">К этой записи не добавлен комментарий.</p>
            <RouterLink class="primary-button history-edit-button" :to="`/journal/${selectedEntry.entry_date}`">Открыть и редактировать <span>→</span></RouterLink>
          </template>
          <div v-else-if="selectedDate" class="history-selected-empty">
            <div class="empty-calendar-icon"><AppIcon name="sparkle" :size="28" /></div>
            <h3>Записи за этот день нет</h3>
            <p>Это просто день без данных. При желании можно добавить отметку за выбранную дату.</p>
            <RouterLink class="secondary-button history-add-button" :to="`/journal/${selectedDate}`">Добавить запись</RouterLink>
          </div>
          <div v-else class="history-selected-empty">
            <div class="empty-calendar-icon"><AppIcon name="calendar" :size="28" /></div>
            <h3>Выбери день в календаре</h3>
            <p>Даты с сохранёнными отметками отмечены небольшой точкой.</p>
          </div>
        </div>
      </section>
    </div>

  </section>
</template>
