<template>
  <div v-loading="pageLoading" class="stats-page ri-workbench">
    <div class="page-top">
      <DatasetStepNav
        :prev-to="`/cleaning/${datasetId}`"
        prev-label="返回清洗"
        :next-to="`/ml/${datasetId}`"
        next-label="去机器学习"
      />
    </div>

    <div class="ri-workbench-body">
      <div class="ri-pane config-pane">
        <h3 class="ri-pane-title">分析配置</h3>
        <div class="ri-pane-scroll">
          <el-form label-position="top" size="small">
            <el-form-item label="数据源">
              <el-radio-group v-model="source">
                <el-radio label="original">原始</el-radio>
                <el-radio label="processed">清洗后</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="分析类型">
              <el-select v-model="analysisType" style="width: 100%">
                <el-option label="分组聚合" value="groupby" />
                <el-option label="相关矩阵" value="correlation" />
                <el-option label="描述性统计" value="describe" />
                <el-option label="频数统计" value="frequency" />
              </el-select>
            </el-form-item>
            <template v-if="analysisType === 'groupby'">
              <el-form-item label="分组列">
                <el-select v-model="groupColumn" filterable style="width: 100%">
                  <el-option v-for="c in columns" :key="c" :label="c" :value="c" />
                </el-select>
              </el-form-item>
              <el-form-item label="数值列">
                <el-select v-model="valueColumn" filterable style="width: 100%">
                  <el-option v-for="c in numericColumns" :key="c" :label="c" :value="c" />
                </el-select>
              </el-form-item>
              <el-form-item label="聚合">
                <el-select v-model="agg" style="width: 100%">
                  <el-option label="求和" value="sum" />
                  <el-option label="均值" value="mean" />
                  <el-option label="计数" value="count" />
                </el-select>
              </el-form-item>
            </template>
            <el-form-item v-if="analysisType === 'frequency'" label="统计列">
              <el-select v-model="freqColumn" filterable style="width: 100%">
                <el-option v-for="c in columns" :key="c" :label="c" :value="c" />
              </el-select>
            </el-form-item>
            <el-button type="primary" :loading="loading" @click="runAnalysis">运行分析</el-button>
            <el-button class="ri-btn-outline" @click="applyPreset">推荐配置</el-button>
          </el-form>
        </div>
      </div>

      <div class="ri-pane result-pane">
        <template v-if="analysisType === 'groupby'">
          <template v-if="groupResult">
            <h3 class="ri-pane-title">
              {{ groupResult.group_column }} × {{ groupResult.value_column }}（{{ groupResult.agg }}）
            </h3>
            <div class="ri-pane-scroll">
              <el-table :data="groupTable" size="small" class="flat-table">
                <el-table-column prop="name" label="分组" />
                <el-table-column prop="value" label="结果" />
              </el-table>
            </div>
          </template>
          <WorkbenchEmpty v-else text="配置参数后点击「运行分析」" @action="runAnalysis" />
        </template>

        <template v-else-if="analysisType === 'correlation'">
          <div v-if="correlationResult" ref="heatRef" class="chart-fill" />
          <WorkbenchEmpty v-else text="配置参数后点击「运行分析」" @action="runAnalysis" />
        </template>

        <template v-else-if="analysisType === 'describe'">
          <template v-if="describeResult && describeTable.length">
            <h3 class="ri-pane-title">数值列描述性统计</h3>
            <div class="ri-pane-scroll">
              <el-table :data="describeTable" size="small" class="flat-table">
                <el-table-column prop="metric" label="指标" width="100" fixed />
                <el-table-column
                  v-for="col in describeResult.columns"
                  :key="col"
                  :prop="col"
                  :label="col"
                  min-width="88"
                />
              </el-table>
            </div>
          </template>
          <WorkbenchEmpty v-else text="点击运行分析查看 count/mean/std 等统计量" @action="runAnalysis" />
        </template>

        <template v-else>
          <template v-if="frequencyResult">
            <h3 class="ri-pane-title">「{{ frequencyResult.column }}」频数 Top {{ frequencyResult.categories.length }}</h3>
            <div ref="freqRef" class="chart-fill" />
          </template>
          <WorkbenchEmpty v-else text="选择列后点击「运行分析」" @action="runAnalysis" />
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import DatasetStepNav from '@/components/DatasetStepNav.vue'
import WorkbenchEmpty from '@/components/WorkbenchEmpty.vue'
import { getColumns, type ColumnInfo } from '@/api/datasets'
import {
  correlationStats,
  describeStats,
  frequencyStats,
  groupByStats,
  type CorrelationResult,
  type DescribeResult,
  type FrequencyResult,
  type GroupByResult,
} from '@/api/statistics'
import { useAnalysisStore } from '@/stores/analysis'
import { useDatasetStore } from '@/stores/dataset'

const route = useRoute()
const datasetId = Number(route.params.id)
const datasetStore = useDatasetStore()
const analysisStore = useAnalysisStore()
const pageState = analysisStore.getStatsState(datasetId)

const loading = ref(false)
const pageLoading = ref(true)
const source = ref(pageState.source)
const analysisType = ref(pageState.analysisType)
const columnInfos = ref<ColumnInfo[]>([])
const groupColumn = ref(pageState.groupColumn)
const valueColumn = ref(pageState.valueColumn)
const freqColumn = ref(pageState.freqColumn)
const agg = ref(pageState.agg)
const groupResult = ref<GroupByResult | null>(pageState.groupResult)
const correlationResult = ref<CorrelationResult | null>(pageState.correlationResult)
const describeResult = ref<DescribeResult | null>(pageState.describeResult)
const frequencyResult = ref<FrequencyResult | null>(pageState.frequencyResult)
const heatRef = ref<HTMLDivElement | null>(null)
const freqRef = ref<HTMLDivElement | null>(null)
let heatChart: echarts.ECharts | null = null
let freqChart: echarts.ECharts | null = null

const columns = computed(() => columnInfos.value.map((c) => c.column_name))
const numericColumns = computed(() => columnInfos.value.filter((c) => c.is_numeric).map((c) => c.column_name))
const groupTable = computed(() => {
  if (!groupResult.value) return []
  return groupResult.value.categories.map((name, i) => ({
    name,
    value: groupResult.value!.values[i],
  }))
})

const describeTable = computed(() => {
  if (!describeResult.value) return []
  const metrics = Object.keys(describeResult.value.stats)
  return metrics.map((metric) => {
    const row: Record<string, string | number> = { metric }
    for (const col of describeResult.value!.columns) {
      const val = describeResult.value!.stats[metric]?.[col]
      row[col] = val != null ? val : '—'
    }
    return row
  })
})

function persistState() {
  analysisStore.patchStats(datasetId, {
    source: source.value,
    analysisType: analysisType.value,
    groupColumn: groupColumn.value,
    valueColumn: valueColumn.value,
    freqColumn: freqColumn.value,
    agg: agg.value,
    groupResult: groupResult.value,
    correlationResult: correlationResult.value,
    describeResult: describeResult.value,
    frequencyResult: frequencyResult.value,
  })
}

watch([source, analysisType, groupColumn, valueColumn, freqColumn, agg], persistState)

function applyPreset() {
  analysisType.value = 'groupby'
  groupColumn.value = columns.value.includes('Region') ? 'Region' : columns.value[0] || ''
  valueColumn.value = columns.value.includes('Sales') ? 'Sales' : numericColumns.value[0] || ''
  freqColumn.value = columns.value.includes('Region') ? 'Region' : columns.value[0] || ''
  agg.value = 'sum'
  persistState()
}

function renderHeatmap(data: CorrelationResult) {
  if (!heatRef.value) return
  if (!heatChart) heatChart = echarts.init(heatRef.value)
  heatChart.setOption({
    backgroundColor: 'transparent',
    tooltip: { position: 'top' },
    grid: { left: 72, right: 24, top: 24, bottom: 72, containLabel: true },
    xAxis: { type: 'category', data: data.columns, axisLabel: { rotate: 35, interval: 0 } },
    yAxis: { type: 'category', data: data.columns },
    visualMap: { min: -1, max: 1, calculable: true, orient: 'horizontal', left: 'center', bottom: 4 },
    series: [{
      type: 'heatmap',
      data: data.matrix.flatMap((row, i) => row.map((v, j) => [j, i, v])),
      label: { show: false },
    }],
  }, true)
  heatChart.resize()
}

function renderFrequency(data: FrequencyResult) {
  if (!freqRef.value) return
  if (!freqChart) freqChart = echarts.init(freqRef.value)
  freqChart.setOption({
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    grid: { left: 48, right: 24, top: 24, bottom: 72, containLabel: true },
    xAxis: {
      type: 'category',
      data: data.categories,
      axisLabel: { rotate: 35, interval: 0 },
    },
    yAxis: { type: 'value', name: '频数' },
    series: [{
      type: 'bar',
      data: data.counts,
      itemStyle: { color: '#2D5A3D' },
    }],
  }, true)
  freqChart.resize()
}

async function runAnalysis() {
  loading.value = true
  try {
    if (analysisType.value === 'groupby') {
      const res = await groupByStats(datasetId, groupColumn.value, valueColumn.value, agg.value, source.value)
      groupResult.value = res.data.data
    } else if (analysisType.value === 'correlation') {
      const res = await correlationStats(datasetId, source.value)
      correlationResult.value = res.data.data
      await nextTick()
      renderHeatmap(res.data.data)
    } else if (analysisType.value === 'describe') {
      const res = await describeStats(datasetId, source.value)
      describeResult.value = res.data.data
    } else {
      const res = await frequencyStats(datasetId, freqColumn.value, source.value)
      frequencyResult.value = res.data.data
      await nextTick()
      renderFrequency(res.data.data)
    }
    persistState()
  } finally {
    loading.value = false
  }
}

function onResize() {
  heatChart?.resize()
  freqChart?.resize()
}

onMounted(async () => {
  datasetStore.setCurrentId(datasetId)
  const res = await getColumns(datasetId)
  columnInfos.value = res.data.data
  if (!pageState.groupResult && !pageState.correlationResult && !pageState.describeResult && !pageState.frequencyResult) {
    applyPreset()
  }
  if (analysisType.value === 'correlation' && correlationResult.value) {
    await nextTick()
    renderHeatmap(correlationResult.value)
  }
  if (analysisType.value === 'frequency' && frequencyResult.value) {
    await nextTick()
    renderFrequency(frequencyResult.value)
  }
  pageLoading.value = false
  window.addEventListener('resize', onResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', onResize)
  heatChart?.dispose()
  freqChart?.dispose()
})
</script>

<style scoped>
.stats-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.config-pane {
  flex: 0 0 280px;
}

.result-pane {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.chart-fill {
  flex: 1;
  width: 100%;
  min-height: 320px;
}

.flat-table :deep(.el-table__inner-wrapper::before) {
  display: none;
}
</style>
