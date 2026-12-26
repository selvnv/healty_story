import { apiRequest } from './client'
import { getCsrfToken } from './auth'

export interface JournalEntry {
  id: string
  entry_date: string
  mood: number
  physical_state: number
  comment: string | null
  created_at: string
  updated_at: string
}

export interface TodayEntryResponse {
  entry_date: string
  entry: JournalEntry | null
}

export interface JournalEntryPayload {
  mood: number
  physical_state: number
  comment: string | null
}

export interface JournalListFilters {
  from?: string
  to?: string
  limit?: number
}

export function getTodayEntry(): Promise<TodayEntryResponse> {
  return apiRequest<TodayEntryResponse>('/journal/today')
}

export function getJournalEntry(entryDate: string): Promise<JournalEntry | null> {
  return apiRequest<JournalEntry | null>(`/journal/${encodeURIComponent(entryDate)}`)
}

export function getJournalEntries(filters: JournalListFilters = {}): Promise<JournalEntry[]> {
  const params = new URLSearchParams()
  if (filters.from) params.set('from', filters.from)
  if (filters.to) params.set('to', filters.to)
  if (filters.limit) params.set('limit', String(filters.limit))
  const query = params.toString()
  return apiRequest<JournalEntry[]>(`/journal${query ? `?${query}` : ''}`)
}

export async function saveJournalEntry(
  entryDate: string,
  payload: JournalEntryPayload,
): Promise<JournalEntry> {
  const csrf = await getCsrfToken()
  return apiRequest<JournalEntry>(`/journal/${encodeURIComponent(entryDate)}`, {
    method: 'PUT',
    headers: { 'X-CSRF-Token': csrf },
    body: JSON.stringify(payload),
  })
}
