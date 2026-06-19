import request from './request'
import type { ApiResponse } from '@/types/api'

export interface CleaningOperation {
  type:
    | 'drop_duplicates'
    | 'drop_na_rows'
    | 'fill_na'
    | 'drop_outliers'
    | 'cap_outliers'
    | 'drop_high_missing_cols'
    | 'convert_type'
  column?: string
  method?: 'mean' | 'median' | 'mode' | 'constant' | 'iqr' | 'zscore' | 'isolation_forest'
  value?: string | number
  threshold?: number
  target_type?: 'numeric' | 'datetime'
}

export interface CleaningStats {
  rows: number
  missing: number
  duplicates: number
  quality_score?: number
}

export interface CleaningComparison {
  original: CleaningStats
  before_run: CleaningStats
  after_run: CleaningStats
  before_rows: number
  after_rows: number
  before_missing: number
  after_missing: number
  before_duplicates: number
  after_duplicates: number
  before_quality?: number
  after_quality?: number
}

export interface CleaningTask {
  id: number
  dataset_id: number
  task_name: string
  status: string
  version?: number
  before_rows: number
  after_rows: number
  before_missing: number
  after_missing: number
  before_quality?: number
  after_quality?: number
  result_path: string | null
  created_at: string
  input_source?: 'original' | 'processed'
  operations?: CleaningOperation[]
  operation_labels?: string[]
  comparison?: CleaningComparison
}

export interface CleaningVersion {
  version: number
  row_count: number
  quality_score: number
  created_at: string
  operation_labels: string[]
  is_current: boolean
}

export interface CleaningTemplate {
  id: number
  name: string
  operations: CleaningOperation[]
  created_at: string
}

export function previewCleaning(datasetId: number, operations: CleaningOperation[]) {
  return request.post<ApiResponse<{ before_run: CleaningStats; after_run: CleaningStats; operation_labels: string[] }>>(
    '/cleaning/preview',
    { dataset_id: datasetId, operations },
  )
}

export function runCleaning(datasetId: number, operations: CleaningOperation[], taskName = '数据清洗') {
  return request.post<ApiResponse<CleaningTask>>('/cleaning/run', {
    dataset_id: datasetId,
    operations,
    task_name: taskName,
  })
}

export function listCleaningTasks(datasetId?: number) {
  return request.get<ApiResponse<CleaningTask[]>>('/cleaning/tasks', {
    params: datasetId ? { dataset_id: datasetId } : {},
  })
}

export function listVersions(datasetId: number) {
  return request.get<ApiResponse<CleaningVersion[]>>(`/cleaning/versions/${datasetId}`)
}

export function rollbackVersion(datasetId: number, version: number) {
  return request.post<ApiResponse<{ current_version: number; quality_score: number }>>('/cleaning/rollback', {
    dataset_id: datasetId,
    version,
  })
}

export function listTemplates() {
  return request.get<ApiResponse<CleaningTemplate[]>>('/cleaning/templates')
}

export function saveTemplate(name: string, operations: CleaningOperation[]) {
  return request.post<ApiResponse<CleaningTemplate>>('/cleaning/templates', { name, operations })
}

export function applyTemplate(templateId: number) {
  return request.post<ApiResponse<CleaningTemplate>>(`/cleaning/templates/${templateId}/apply`)
}
