import request from './request'
import type { ApiResponse } from '@/types/api'

export interface OperationLog {
  id: number
  action_type: string
  target_type: string
  target_id: number | null
  description: string
  created_at: string
}

export function listLogs(params?: {
  action_type?: string
  dataset_id?: number
}) {
  return request.get<ApiResponse<OperationLog[]>>('/logs', { params })
}
