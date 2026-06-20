import request from './request'
import type { ApiResponse } from '@/types/api'

export interface MlMetrics {
  silhouette?: number
  calinski_harabasz?: number
  davies_bouldin?: number
  accuracy?: number
  precision?: number
  recall?: number
  f1?: number
  mae?: number
  rmse?: number
  r2?: number
  n_clusters?: number
  n_noise?: number
}

export interface PcaPoint {
  x: number
  y: number
  cluster?: number
}

export interface MlAlgorithmResult {
  algorithm: string
  metrics: MlMetrics
  cluster_sizes?: Record<string, number>
  cluster_means?: { cluster: number; size: number; means: Record<string, number> }[]
  pca?: { points: PcaPoint[] }
  confusion_matrix?: { labels: number[]; matrix: number[][] }
  feature_importance?: { feature: string; importance: number }[]
  prediction_scatter?: { actual: number; predicted: number }[]
  insights?: string[]
  warning?: string | null
  task_id?: number
}

export interface MlRunResponse {
  dataset_id: number
  feature_columns?: string[]
  target_column?: string
  label?: string
  sampled_rows?: number
  original_rows?: number
  results: MlAlgorithmResult[]
}

export interface AnalysisTaskSummary {
  id: number
  dataset_id: number
  task_name: string
  analysis_type: string
  algorithm: string
  created_at: string
}

export interface AnalysisTaskDetail extends AnalysisTaskSummary {
  feature_columns: string[]
  target_column?: string
  params: Record<string, unknown>
  metrics: MlAlgorithmResult
}

export function runClustering(datasetId: number, source: 'original' | 'processed' = 'processed') {
  return request.post<ApiResponse<MlRunResponse>>('/ml/clustering', {
    dataset_id: datasetId,
    source,
    algorithms: ['kmeans', 'dbscan'],
    params: { n_clusters: 4, eps: 0.5, min_samples: 5 },
  })
}

export function runClassification(datasetId: number, source: 'original' | 'processed' = 'processed') {
  return request.post<ApiResponse<MlRunResponse>>('/ml/classification', {
    dataset_id: datasetId,
    source,
    target_column: 'Profit',
    algorithms: ['logistic_regression', 'random_forest', 'decision_tree'],
  })
}

export function runRegression(datasetId: number, source: 'original' | 'processed' = 'processed') {
  return request.post<ApiResponse<MlRunResponse>>('/ml/regression', {
    dataset_id: datasetId,
    source,
    target_column: 'Sales',
    algorithms: ['linear_regression', 'random_forest', 'gradient_boosting'],
  })
}

export interface DimensionReductionResponse {
  dataset_id: number
  feature_columns: string[]
  pca: { points: PcaPoint[]; n_components: number }
}

export function runDimensionReduction(datasetId: number, source: 'original' | 'processed' = 'processed') {
  return request.post<ApiResponse<DimensionReductionResponse>>('/ml/dimension-reduction', {
    dataset_id: datasetId,
    source,
  })
}

export function listMlTasks(datasetId?: number) {
  return request.get<ApiResponse<AnalysisTaskSummary[]>>('/ml/tasks', {
    params: datasetId ? { dataset_id: datasetId } : {},
  })
}

export function getMlTask(taskId: number) {
  return request.get<ApiResponse<AnalysisTaskDetail>>(`/ml/tasks/${taskId}`)
}
