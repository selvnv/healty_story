import { apiRequest } from './client'
import { getCsrfToken } from './auth'

export type ReportPreset = '7d' | '30d' | '90d' | 'all' | 'custom'

export interface ReportFilters {
  preset: ReportPreset
  date_from?: string
  date_to?: string
}

export interface ReportObservation {
  title: string
  description: string
}

export interface ReportContent {
  title: string
  overall_summary: string
  observations: ReportObservation[]
  watch_points: string[]
  specialist_discussion: string[]
  limitations: string
}

export interface AIStatus {
  configured: boolean
  model: string | null
  prompt_version: string
}

export interface AIReportSummary {
  id: string
  period_start: string
  period_end: string
  entries_count: number
  model: string
  created_at: string
}

export interface AIReport extends AIReportSummary {
  content: ReportContent
  prompt_version: string
}

export async function getAIStatus(): Promise<AIStatus> {
  return apiRequest<AIStatus>('/reports/status')
}

export async function getReports(): Promise<AIReportSummary[]> {
  return apiRequest<AIReportSummary[]>('/reports?limit=30')
}

export async function getReport(reportId: string): Promise<AIReport> {
  return apiRequest<AIReport>(`/reports/${reportId}`)
}

export async function generateReport(
  filters: ReportFilters,
): Promise<AIReport> {
  const csrfToken = await getCsrfToken()
  return apiRequest<AIReport>('/reports', {
    method: 'POST',
    headers: { 'X-CSRF-Token': csrfToken },
    body: JSON.stringify({ ...filters, consent: true }),
  })
}

export async function deleteReport(reportId: string): Promise<void> {
  const csrfToken = await getCsrfToken()
  return apiRequest<void>(`/reports/${reportId}`, {
    method: 'DELETE',
    headers: { 'X-CSRF-Token': csrfToken },
  })
}
