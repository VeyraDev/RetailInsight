import request from './request'
import type { ApiResponse } from '@/types/api'

export interface DatasetSummary {
  id: number
  dataset_name: string
  file_name: string
  file_type: string
  row_count: number
  column_count: number
  missing_count: number
  duplicate_count: number
  quality_score?: number
  current_version: number
  has_processed: boolean
  created_at: string
}

export interface ColumnInfo {
  id: number
  column_name: string
  data_type: string
  missing_count: number
  missing_rate: number
  unique_count: number
  is_numeric: boolean
  outlier_iqr?: number
  outlier_zscore?: number
  outlier_iforest?: number
  outlier_union?: number
}

export interface DatasetDetail extends DatasetSummary {
  columns: ColumnInfo[]
  processed_path?: string | null
}

export interface PreviewData {
  columns: string[]
  rows: Record<string, unknown>[]
  page: number
  page_size: number
  total_rows: number
  total_pages: number
  source: string
}

export function uploadDataset(file: File, datasetName?: string) {
  const form = new FormData()
  form.append('file', file)
  if (datasetName) form.append('dataset_name', datasetName)
  return request.post<ApiResponse<DatasetSummary>>('/datasets/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function listDatasets() {
  return request.get<ApiResponse<DatasetSummary[]>>('/datasets')
}

export function getDataset(id: number) {
  return request.get<ApiResponse<DatasetDetail>>(`/datasets/${id}`)
}

export function previewDataset(id: number, page = 1, source: 'original' | 'processed' = 'original') {
  return request.get<ApiResponse<PreviewData>>(`/datasets/${id}/preview`, {
    params: { page, source },
  })
}

export function getColumns(id: number, source: 'auto' | 'original' | 'processed' = 'auto') {
  return request.get<ApiResponse<ColumnInfo[]>>(`/datasets/${id}/columns`, {
    params: { source },
  })
}

export function deleteDataset(id: number) {
  return request.delete<ApiResponse<null>>(`/datasets/${id}`)
}
