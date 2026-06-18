import request from './request'
import type { ApiResponse } from '@/types/api'

export interface GroupByResult {
  group_column: string
  value_column: string
  agg: string
  categories: string[]
  values: number[]
}

export interface CorrelationResult {
  columns: string[]
  matrix: number[][]
}

export function describeStats(datasetId: number, source: 'original' | 'processed' = 'processed') {
  return request.post<ApiResponse<{ columns: string[]; stats: Record<string, Record<string, number>> }>>(
    '/statistics/describe',
    { dataset_id: datasetId, source },
  )
}

export function groupByStats(
  datasetId: number,
  groupColumn: string,
  valueColumn: string,
  agg = 'sum',
  source: 'original' | 'processed' = 'processed',
) {
  return request.post<ApiResponse<GroupByResult>>('/statistics/groupby', {
    dataset_id: datasetId,
    source,
    group_column: groupColumn,
    value_column: valueColumn,
    agg,
  })
}

export function correlationStats(datasetId: number, source: 'original' | 'processed' = 'processed') {
  return request.post<ApiResponse<CorrelationResult>>('/statistics/correlation', {
    dataset_id: datasetId,
    source,
  })
}
