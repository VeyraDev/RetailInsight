import request from './request'
import type { ApiResponse } from '@/types/api'

export interface ColumnIssue {
  column_name: string
  missing_count: number
  missing_rate: number
  is_numeric: boolean
  outlier_iqr: number
  outlier_zscore: number
  outlier_iforest?: number
  outlier_union: number
}

export interface QualityReport {
  dataset_id: number
  source: string
  quality_score: number
  row_count: number
  column_count: number
  missing_count: number
  duplicate_count: number
  outlier_count: number
  missing_rate: number
  duplicate_rate: number
  outlier_rate: number
  column_issues: ColumnIssue[]
  suggestions: string[]
}

export function getQuality(datasetId: number, source: 'original' | 'processed' = 'original') {
  return request.get<ApiResponse<QualityReport>>(`/quality/${datasetId}`, { params: { source } })
}

export function checkQuality(datasetId: number, source: 'original' | 'processed' = 'original') {
  return request.post<ApiResponse<QualityReport>>('/quality/check', { dataset_id: datasetId, source })
}
