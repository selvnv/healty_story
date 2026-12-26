import { apiRequest, downloadFile } from './client'

export type AnalyticsPreset = '7d' | '30d' | '90d' | 'all' | 'custom'
export type ExportFormat = 'csv' | 'json'

export interface RatingDistributionItem {
  rating: number
  label: string
  count: number
}

export interface AnalyticsPoint {
  entry_date: string
  mood: number
  physical_state: number
}

export interface AnalyticsSummary {
  period_start: string
  period_end: string
  timezone: string
  entries_count: number
  mood_average: number | null
  physical_state_average: number | null
  mood_distribution: RatingDistributionItem[]
  physical_state_distribution: RatingDistributionItem[]
  points: AnalyticsPoint[]
}

export interface AnalyticsFilters {
  preset: AnalyticsPreset
  from?: string
  to?: string
}

export function getAnalyticsSummary(filters: AnalyticsFilters = { preset: '30d' }): Promise<AnalyticsSummary> {
  const params = new URLSearchParams({ preset: filters.preset })
  if (filters.from) params.set('from', filters.from)
  if (filters.to) params.set('to', filters.to)
  return apiRequest<AnalyticsSummary>(`/analytics/summary?${params.toString()}`)
}

export function downloadJournalExport(
  format: ExportFormat,
  period: { from: string; to: string },
): Promise<void> {
  const params = new URLSearchParams({ format, from: period.from, to: period.to })
  return downloadFile(
    `/analytics/export?${params.toString()}`,
    `health-tracker-export.${format}`,
  )
}
