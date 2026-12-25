import { apiRequest } from './client'

export interface ReadinessStatus {
  status: string
  database: string
}

export function getReadinessStatus(): Promise<ReadinessStatus> {
  return apiRequest<ReadinessStatus>('/health/ready')
}
