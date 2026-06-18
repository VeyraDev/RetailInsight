import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { MlAlgorithmResult } from '@/api/ml'
import type { CorrelationResult, GroupByResult } from '@/api/statistics'

export interface MlPageState {
  source: 'original' | 'processed'
  activeTab: string
  clusterResults: MlAlgorithmResult[]
  classResults: MlAlgorithmResult[]
  regressResults: MlAlgorithmResult[]
}

export interface StatsPageState {
  source: 'original' | 'processed'
  analysisType: 'groupby' | 'correlation'
  groupColumn: string
  valueColumn: string
  agg: string
  groupResult: GroupByResult | null
  correlationResult: CorrelationResult | null
}

function defaultMlState(): MlPageState {
  return {
    source: 'original',
    activeTab: 'clustering',
    clusterResults: [],
    classResults: [],
    regressResults: [],
  }
}

function defaultStatsState(): StatsPageState {
  return {
    source: 'processed',
    analysisType: 'groupby',
    groupColumn: 'Region',
    valueColumn: 'Sales',
    agg: 'sum',
    groupResult: null,
    correlationResult: null,
  }
}

export const useAnalysisStore = defineStore('analysis', () => {
  const mlByDataset = ref<Record<number, MlPageState>>({})
  const statsByDataset = ref<Record<number, StatsPageState>>({})

  function getMlState(datasetId: number): MlPageState {
    if (!mlByDataset.value[datasetId]) {
      mlByDataset.value[datasetId] = defaultMlState()
    }
    return mlByDataset.value[datasetId]
  }

  function getStatsState(datasetId: number): StatsPageState {
    if (!statsByDataset.value[datasetId]) {
      statsByDataset.value[datasetId] = defaultStatsState()
    }
    return statsByDataset.value[datasetId]
  }

  function patchMl(datasetId: number, patch: Partial<MlPageState>) {
    mlByDataset.value[datasetId] = { ...getMlState(datasetId), ...patch }
  }

  function patchStats(datasetId: number, patch: Partial<StatsPageState>) {
    statsByDataset.value[datasetId] = { ...getStatsState(datasetId), ...patch }
  }

  return { getMlState, getStatsState, patchMl, patchStats }
})
