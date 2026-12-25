import { apiRequest } from './client'
import { getCsrfToken } from './auth'

export type Gender = 'female' | 'male' | 'other' | 'prefer_not_to_say' | null

export interface ProfileData {
  gender: Gender
  birth_date: string | null
  health_conditions: string | null
  timezone: string
  updated_at: string
}

export interface ProfileUpdate {
  gender: Gender
  birth_date: string | null
  health_conditions: string | null
  timezone: string
}

export interface WeightRecord {
  id: string
  weight_kg: string | number
  measured_at: string
}

export function getProfile(): Promise<ProfileData> {
  return apiRequest<ProfileData>('/profile')
}

export async function saveProfile(payload: ProfileUpdate): Promise<ProfileData> {
  const csrf = await getCsrfToken()
  return apiRequest<ProfileData>('/profile', {
    method: 'PUT',
    headers: { 'X-CSRF-Token': csrf },
    body: JSON.stringify(payload),
  })
}

export function getWeightRecords(): Promise<WeightRecord[]> {
  return apiRequest<WeightRecord[]>('/weight?limit=50')
}

export async function addWeightRecord(weightKg: number): Promise<WeightRecord> {
  const csrf = await getCsrfToken()
  return apiRequest<WeightRecord>('/weight', {
    method: 'POST',
    headers: { 'X-CSRF-Token': csrf },
    body: JSON.stringify({ weight_kg: weightKg }),
  })
}

export async function removeWeightRecord(id: string): Promise<void> {
  const csrf = await getCsrfToken()
  return apiRequest<void>(`/weight/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    headers: { 'X-CSRF-Token': csrf },
  })
}
