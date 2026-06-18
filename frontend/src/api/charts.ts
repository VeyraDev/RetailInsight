import request from './request'
import type { ApiResponse } from '@/types/api'

export interface ChartData {
  chart_type: string
  title: string
  categories: string[]
  series: { name: string; data: number[] | number[][] }[]
  x_axis_name: string
  y_axis_name: string
  matrix?: number[][]
  labels?: string[]
  template_id?: string
  config?: Record<string, unknown>
}

export interface ChartTemplate {
  id: string
  name: string
  description: string
  chart_type: string
  x_column: string
  y_column: string
  agg: string
  time_grain?: string
}

export interface ChartSummary {
  id: number
  dataset_id: number
  chart_name: string
  chart_type: string
  created_at: string
}

export interface ChartGenerateParams {
  dataset_id: number
  chart_type?: string
  source: 'original' | 'processed'
  group_column?: string
  value_column?: string
  x_column?: string
  y_column?: string
  agg?: 'sum' | 'mean' | 'count' | 'max' | 'min' | 'none'
  template_id?: string
  time_grain?: string
  title?: string
}

export function listChartTemplates() {
  return request.get<ApiResponse<ChartTemplate[]>>('/charts/templates')
}

export function generateChart(params: ChartGenerateParams) {
  return request.post<ApiResponse<ChartData>>('/charts/generate', params)
}

export function saveChart(
  datasetId: number,
  chartName: string,
  chartType: string,
  config: Record<string, unknown>,
  chartData?: ChartData,
) {
  return request.post<ApiResponse<ChartSummary>>('/charts/save', {
    dataset_id: datasetId,
    chart_name: chartName,
    chart_type: chartType,
    config,
    chart_data: chartData,
  })
}

export function listCharts(datasetId?: number) {
  return request.get<ApiResponse<ChartSummary[]>>('/charts', {
    params: datasetId ? { dataset_id: datasetId } : {},
  })
}

export function getChart(chartId: number) {
  return request.get<ApiResponse<{ chart_data: ChartData; config: Record<string, unknown> } & ChartSummary>>(
    `/charts/${chartId}`,
  )
}

export function deleteChart(chartId: number) {
  return request.delete<ApiResponse<null>>(`/charts/${chartId}`)
}
