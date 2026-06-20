<template>
  <div v-loading="!ready" class="ml-page ri-workbench">
    <div class="page-top">
      <DatasetStepNav
        v-if="ready"
        :prev-to="`/statistics/${datasetId}`"
        prev-label="返回统计"
        :next-to="`/charts/${datasetId}`"
        next-label="去可视化"
      />
    </div>

    <div v-if="ready" class="ml-toolbar">
      <el-radio-group v-model="source" size="small">
        <el-radio-button label="processed" :disabled="!hasProcessed">清洗后数据</el-radio-button>
        <el-radio-button label="original">原始数据</el-radio-button>
      </el-radio-group>
      <el-button class="ri-btn-outline" size="small" @click="applyPreset">推荐配置</el-button>
      <span v-if="!hasProcessed" class="hint">尚无清洗后数据，请先在「数据清洗」执行流水线，或使用原始数据。</span>
    </div>

    <el-alert
      v-if="ready && columnHint"
      class="column-hint"
      :title="columnHint"
      type="warning"
      show-icon
      :closable="false"
    />

    <el-tabs v-if="ready" v-model="activeTab" class="ml-tabs">
      <el-tab-pane label="订单价值分群" name="clustering" class="ml-tab-pane">
        <p v-if="clusterSampleNote" class="tab-hint">{{ clusterSampleNote }}</p>
        <el-button type="primary" :loading="running" :disabled="running" @click="runCluster">
          运行聚类（KMeans vs DBSCAN）
        </el-button>
        <MlResultPanel v-if="clusterResults.length" :results="clusterResults" type="clustering" />
        <WorkbenchEmpty v-else text="点击运行聚类分析" @action="runCluster" />
      </el-tab-pane>

      <el-tab-pane label="亏损订单识别" name="classification" class="ml-tab-pane">
        <p class="tab-hint">{{ classLabelHint }}</p>
        <el-button type="primary" :loading="running" :disabled="running" @click="runClassify">
          运行分类（逻辑回归 vs 随机森林 vs 决策树）
        </el-button>
        <MlResultPanel v-if="classResults.length" :results="classResults" type="classification" />
        <WorkbenchEmpty v-else text="点击运行分类分析" @action="runClassify" />
      </el-tab-pane>

      <el-tab-pane label="销售额预测" name="regression" class="ml-tab-pane">
        <p class="tab-hint">目标变量：Sales</p>
        <el-button type="primary" :loading="running" :disabled="running" @click="runRegress">
          运行回归（线性回归 vs 随机森林 vs 梯度提升）
        </el-button>
        <MlResultPanel v-if="regressResults.length" :results="regressResults" type="regression" />
        <WorkbenchEmpty v-else text="点击运行回归分析" @action="runRegress" />
      </el-tab-pane>
      <el-tab-pane label="业务特征分布" name="pca" class="ml-tab-pane">
        <p class="tab-hint">对 Sales / Profit / Quantity / Discount 等数值特征做 PCA 二维投影</p>
        <el-button type="primary" :loading="running" :disabled="running" @click="runPca">
          运行 PCA 降维
        </el-button>
        <div v-if="pcaPoints.length" ref="pcaRef" class="pca-chart" />
        <WorkbenchEmpty v-else text="点击运行 PCA 查看业务特征分布" @action="runPca" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import DatasetStepNav from '@/components/DatasetStepNav.vue'
import MlResultPanel from '@/components/MlResultPanel.vue'
import WorkbenchEmpty from '@/components/WorkbenchEmpty.vue'
import { useDatasetRouteId } from '@/composables/useDatasetRouteId'
import { getColumns } from '@/api/datasets'
import { useAnalysisStore } from '@/stores/analysis'
import {
  runClassification,
  runClustering,
  runDimensionReduction,
  runRegression,
  type MlAlgorithmResult,
} from '@/api/ml'

const { datasetId, hasProcessed, ready } = useDatasetRouteId()
const analysisStore = useAnalysisStore()

const running = ref(false)
const source = ref(analysisStore.getMlState(0).source)
const activeTab = ref(analysisStore.getMlState(0).activeTab)
const clusterResults = ref<MlAlgorithmResult[]>(analysisStore.getMlState(0).clusterResults)
const classResults = ref<MlAlgorithmResult[]>(analysisStore.getMlState(0).classResults)
const regressResults = ref<MlAlgorithmResult[]>(analysisStore.getMlState(0).regressResults)
const pcaPoints = ref<{ x: number; y: number }[]>(analysisStore.getMlState(0).pcaPoints)
const pcaRef = ref<HTMLDivElement | null>(null)
let pcaChart: echarts.ECharts | null = null
const columnHint = ref('')
const clusterSampleNote = ref('')
const hasProfitColumn = ref(true)

const classLabelHint = computed(() =>
  hasProfitColumn.value
    ? '目标标签：Profit < 0 为亏损订单'
    : '当前数据无利润列，将自动用「销售额下四分位」识别低价值订单',
)

const NUMERIC_HINTS = ['sales', 'profit', 'quantity', 'discount', '销售额', '利润', '数量', '折扣']

function persistMlState() {
  if (!datasetId.value) return
  analysisStore.patchMl(datasetId.value, {
    source: source.value,
    activeTab: activeTab.value,
    clusterResults: clusterResults.value,
    classResults: classResults.value,
    regressResults: regressResults.value,
    pcaPoints: pcaPoints.value,
  })
}

watch([source, activeTab, clusterResults, classResults, regressResults, pcaPoints], persistMlState, { deep: true })

watch(datasetId, (id) => {
  if (!id) return
  const s = analysisStore.getMlState(id)
  source.value = s.source
  activeTab.value = s.activeTab
  clusterResults.value = s.clusterResults
  classResults.value = s.classResults
  regressResults.value = s.regressResults
  pcaPoints.value = s.pcaPoints
}, { immediate: true })

watch(ready, async (v) => {
  if (!v || !datasetId.value) return
  try {
    const res = await getColumns(datasetId.value)
    const names = res.data.data.map((c) => c.column_name.toLowerCase())
    hasProfitColumn.value = names.some((n) => n === 'profit' || n.includes('利润'))
    const hasNumeric = res.data.data.some((c) => c.is_numeric)
    const hasRetail = NUMERIC_HINTS.some((h) => names.some((n) => n.includes(h)))
    if (!hasNumeric) {
      columnHint.value = '当前数据集缺少数值列，机器学习无法运行。请使用含销售额/利润等数值字段的 CSV（如 Superstore）。'
    } else if (!hasRetail) {
      columnHint.value = '未识别到典型零售字段（Sales/Profit 等），将自动选用数值列分析。'
    } else {
      columnHint.value = ''
    }
  } catch {
    columnHint.value = ''
  }
})

function applyPreset() {
  source.value = hasProcessed.value ? 'processed' : 'original'
  activeTab.value = 'clustering'
  persistMlState()
}

async function runCluster() {
  if (!datasetId.value) return
  running.value = true
  try {
    const res = await runClustering(datasetId.value, source.value)
    clusterResults.value = res.data.data.results
    const sampled = res.data.data.sampled_rows
    const original = res.data.data.original_rows
    if (sampled != null && original != null && original > sampled) {
      clusterSampleNote.value =
        `为保证 Web 交互性能，聚类分析对 ${original} 行数据抽样 ${sampled} 行（random_state=42），结果可复现。`
    } else {
      clusterSampleNote.value = ''
    }
    ElMessage.success('聚类分析完成')
  } catch {
    /* 拦截器已提示具体原因 */
  } finally {
    running.value = false
  }
}

async function runClassify() {
  if (!datasetId.value) return
  running.value = true
  try {
    const res = await runClassification(datasetId.value, source.value)
    classResults.value = res.data.data.results
    if (res.data.data.label) {
      ElMessage.success(`分类分析完成：${res.data.data.label}`)
    } else {
      ElMessage.success('分类分析完成')
    }
  } catch {
    /* 拦截器已提示 */
  } finally {
    running.value = false
  }
}

async function runRegress() {
  if (!datasetId.value) return
  running.value = true
  try {
    const res = await runRegression(datasetId.value, source.value)
    regressResults.value = res.data.data.results
    ElMessage.success('回归分析完成')
  } catch {
    /* 拦截器已提示 */
  } finally {
    running.value = false
  }
}

function renderPcaChart() {
  if (!pcaRef.value || !pcaPoints.value.length) return
  if (!pcaChart) pcaChart = echarts.init(pcaRef.value)
  pcaChart.setOption({
    backgroundColor: 'transparent',
    title: { text: 'PCA 业务特征分布', left: 'center', textStyle: { color: '#2D5A3D', fontSize: 16 } },
    tooltip: { trigger: 'item', formatter: (p: { value: number[] }) => `PC1: ${p.value[0]}<br/>PC2: ${p.value[1]}` },
    grid: { left: 48, right: 24, top: 48, bottom: 48, containLabel: true },
    xAxis: { type: 'value', name: 'PC1', scale: true },
    yAxis: { type: 'value', name: 'PC2', scale: true },
    series: [{
      type: 'scatter',
      data: pcaPoints.value.map((p) => [p.x, p.y]),
      symbolSize: 6,
      itemStyle: { color: '#C17A3A', opacity: 0.75 },
    }],
  }, true)
  pcaChart.resize()
}

async function runPca() {
  if (!datasetId.value) return
  running.value = true
  try {
    const res = await runDimensionReduction(datasetId.value, source.value)
    pcaPoints.value = res.data.data.pca.points
    await nextTick()
    renderPcaChart()
    ElMessage.success(`PCA 完成（特征：${res.data.data.feature_columns.join('、')}）`)
  } catch {
    /* 拦截器已提示 */
  } finally {
    running.value = false
  }
}

watch(pcaPoints, async () => {
  if (pcaPoints.value.length) {
    await nextTick()
    renderPcaChart()
  }
})

watch(activeTab, async (tab) => {
  if (tab === 'pca' && pcaPoints.value.length) {
    await nextTick()
    renderPcaChart()
  }
})

onUnmounted(() => {
  pcaChart?.dispose()
})

</script>

<style scoped>
.ml-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.ml-toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding-bottom: 10px;
  flex-shrink: 0;
}

.ml-toolbar .hint {
  font-size: 12px;
  color: var(--ri-text-muted);
}

.column-hint {
  margin-bottom: 8px;
  flex-shrink: 0;
}

.ml-tabs {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-top: 1px solid var(--ri-divider);
}

.ml-tabs :deep(.el-tabs) {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.ml-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
  padding: 0 4px;
}

.ml-tabs :deep(.el-tabs__content) {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 12px 4px;
}

.ml-tab-pane {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 280px;
}

.tab-hint {
  color: var(--ri-text-muted);
  font-size: 13px;
  margin: 0;
}

.pca-chart {
  width: 100%;
  min-height: 360px;
  flex: 1;
}
</style>
