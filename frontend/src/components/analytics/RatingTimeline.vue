<script setup lang="ts">
import { computed } from 'vue'
import type { AnalyticsPoint } from '@/api/analytics'
import AppIcon from '@/components/AppIcon.vue'

const props = defineProps<{
  title: string
  description: string
  points: AnalyticsPoint[]
  field: 'mood' | 'physical_state'
  periodStart: string
  periodEnd: string
}>()

const plotLeft = 42
const plotRight = 620
const plotTop = 18
const plotBottom = 122
const plotHeight = plotBottom - plotTop

function dayNumber(value: string): number {
  const [year, month, day] = value.split('-').map(Number)
  return Math.floor(Date.UTC(year, month - 1, day) / 86_400_000)
}

function formatShortDate(value: string): string {
  const [year, month, day] = value.split('-').map(Number)
  return new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short' })
    .format(new Date(year, month - 1, day, 12))
}

const startNumber = computed(() => dayNumber(props.periodStart))
const endNumber = computed(() => dayNumber(props.periodEnd))
const daySpan = computed(() => Math.max(1, endNumber.value - startNumber.value))

const chartPoints = computed(() => props.points.map((point) => {
  const value = point[props.field]
  const x = plotLeft + ((dayNumber(point.entry_date) - startNumber.value) / daySpan.value) * (plotRight - plotLeft)
  const y = plotBottom - ((value - 1) / 3) * plotHeight
  return { ...point, x, y, value }
}))

const linePoints = computed(() => chartPoints.value.map((point) => `${point.x},${point.y}`).join(' '))

const yLevels = [1, 2, 3, 4].map((rating) => ({
  rating,
  y: plotBottom - ((rating - 1) / 3) * plotHeight,
}))

type AxisLabel = { x: number; label: string; anchor: 'start' | 'middle' | 'end' }

const xLabels = computed<AxisLabel[]>(() => {
  if (props.periodStart === props.periodEnd) {
    return [{ x: (plotLeft + plotRight) / 2, label: formatShortDate(props.periodStart), anchor: 'middle' }]
  }
  const endpoints: AxisLabel[] = [
    { x: plotLeft, label: formatShortDate(props.periodStart), anchor: 'start' },
    { x: plotRight, label: formatShortDate(props.periodEnd), anchor: 'end' },
  ]
  if (daySpan.value < 2) return endpoints
  const middleDay = Math.floor((startNumber.value + endNumber.value) / 2)
  const middleDate = new Date(middleDay * 86_400_000).toISOString().slice(0, 10)
  return [endpoints[0], { x: (plotLeft + plotRight) / 2, label: formatShortDate(middleDate), anchor: 'middle' }, endpoints[1]]
})

const ratingColors: Record<number, string> = {
  1: '#c88d86',
  2: '#d3b17b',
  3: '#70a99d',
  4: '#4d8c88',
}

function pointColor(rating: number): string {
  return ratingColors[rating] ?? '#70a99d'
}
</script>

<template>
  <section class="analytics-card analytics-timeline-card">
    <div class="analytics-card-heading">
      <div>
        <h2>{{ title }}</h2>
        <p>{{ description }}</p>
      </div>
      <span class="analytics-card-mark"><AppIcon name="analytics" :size="22" /></span>
    </div>

    <div v-if="!points.length" class="analytics-chart-empty">
      В выбранном периоде пока нет записей.
    </div>
    <div v-else class="analytics-chart-wrap">
      <svg
        class="analytics-timeline-svg"
        viewBox="0 0 640 158"
        preserveAspectRatio="none"
        role="img"
        :aria-label="`${title}: точки соответствуют сохранённым ежедневным оценкам`"
      >
        <g v-for="level in yLevels" :key="level.rating">
          <line x1="42" :y1="level.y" x2="620" :y2="level.y" class="analytics-grid-line" />
          <text x="24" :y="level.y + 3" class="analytics-axis-label">{{ level.rating }}</text>
        </g>
        <polyline
          v-if="chartPoints.length > 1"
          :points="linePoints"
          fill="none"
          :class="['analytics-series-line', field === 'mood' ? 'mood-series' : 'physical-series']"
        />
        <g v-for="point in chartPoints" :key="point.entry_date">
          <rect
            :x="point.x - 4"
            :y="point.y - 4"
            width="8"
            height="8"
            :fill="pointColor(point.value)"
            class="analytics-point-square"
          >
            <title>{{ formatShortDate(point.entry_date) }} — {{ point.value }}/4</title>
          </rect>
        </g>
        <g v-for="label in xLabels" :key="`${label.x}-${label.label}`">
          <text :x="label.x" y="149" :text-anchor="label.anchor" class="analytics-date-label">
            {{ label.label }}
          </text>
        </g>
      </svg>
      <div class="analytics-chart-note">Показаны только сохранённые записи — пропущенные дни не заполняются.</div>
    </div>
  </section>
</template>
