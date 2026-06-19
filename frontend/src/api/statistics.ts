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

export interface DescribeResult {
  columns: string[]
  stats: Record<string, Record<string, number>>
}

export interface FrequencyResult {
  column: string
  categories: string[]
  counts: number[]
}

export function describeStats(datasetId: number, source: 'original' | 'processed' = 'processed') {
  return request.post<ApiResponse<{ columns: string[]; stats: Record<string, Record<string, number>> }>>(
    '/statistics/describe',
    { dataset_id: datasetId, source },
  )
}

export function frequencyStats(
  datasetId: number,
  column: string,
  source: 'original' | 'processed' = 'processed',
  topN = 20,
) {
  return request.post<ApiResponse<FrequencyResult>>('/statistics/frequency', {
    dataset_id: datasetId,
    source,
    column,
    top_n: topN,
  })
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
