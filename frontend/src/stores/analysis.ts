import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { MlAlgorithmResult } from '@/api/ml'
import type { CorrelationResult, DescribeResult, FrequencyResult, GroupByResult } from '@/api/statistics'

export interface MlPageState {
  source: 'original' | 'processed'
  activeTab: string
  clusterResults: MlAlgorithmResult[]
  classResults: MlAlgorithmResult[]
  regressResults: MlAlgorithmResult[]
  pcaPoints: { x: number; y: number }[]
}

export interface StatsPageState {
  source: 'original' | 'processed'
  analysisType: 'groupby' | 'correlation' | 'describe' | 'frequency'
  groupColumn: string
  valueColumn: string
  freqColumn: string
  agg: string
  groupResult: GroupByResult | null
  correlationResult: CorrelationResult | null
  describeResult: DescribeResult | null
  frequencyResult: FrequencyResult | null
}

function defaultMlState(): MlPageState {
  return {
    source: 'original',
    activeTab: 'clustering',
    clusterResults: [],
    classResults: [],
    regressResults: [],
    pcaPoints: [],
  }
}

function defaultStatsState(): StatsPageState {
  return {
    source: 'processed',
    analysisType: 'groupby',
    groupColumn: 'Region',
    valueColumn: 'Sales',
    freqColumn: 'Region',
    agg: 'sum',
    groupResult: null,
    correlationResult: null,
    describeResult: null,
    frequencyResult: null,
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
