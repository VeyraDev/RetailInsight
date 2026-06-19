<template>
  <div class="ml-results">
    <el-row v-for="result in results" :key="result.algorithm" :gutter="20" class="result-row">
      <el-col :span="24">
        <h3>{{ algoLabel(result.algorithm) }}</h3>
        <el-alert v-if="result.warning" :title="result.warning" type="warning" show-icon :closable="false" />
      </el-col>

      <el-col :xs="24" :md="10">
        <el-table :data="metricsTable(result)" size="small" class="flat-metrics">
          <el-table-column prop="name" label="指标" width="120" />
          <el-table-column prop="value" label="值" />
        </el-table>
        <ul v-if="result.insights?.length" class="insights">
          <li v-for="(tip, i) in result.insights" :key="i">{{ tip }}</li>
        </ul>
      </el-col>

      <el-col :xs="24" :md="14">
        <div :ref="(el) => setChartRef(result.algorithm, el)" class="chart-box" />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import type { MlAlgorithmResult } from '@/api/ml'

const props = defineProps<{
  results: MlAlgorithmResult[]
  type: 'clustering' | 'classification' | 'regression'
}>()

const chartRefs = new Map<string, HTMLDivElement>()
const charts = new Map<string, echarts.ECharts>()

function setChartRef(algo: string, el: unknown) {
  if (el instanceof HTMLDivElement) chartRefs.set(algo, el)
}

const ALGO_NAMES: Record<string, string> = {
  kmeans: 'KMeans 聚类',
  dbscan: 'DBSCAN 聚类',
  logistic_regression: '逻辑回归',
  random_forest: '随机森林',
  decision_tree: '决策树',
  linear_regression: '线性回归',
  gradient_boosting: '梯度提升回归',
}

function algoLabel(a: string) {
  return ALGO_NAMES[a] || a
}

function metricsTable(r: MlAlgorithmResult) {
  const m = r.metrics
  const rows: { name: string; value: string }[] = []
  if (props.type === 'clustering') {
    if (m.silhouette != null) rows.push({ name: '轮廓系数', value: String(m.silhouette) })
    rows.push({ name: '簇数量', value: String(m.n_clusters ?? '-') })
    rows.push({ name: '噪声点', value: String(m.n_noise ?? 0) })
  } else if (props.type === 'classification') {
    rows.push({ name: 'Accuracy', value: String(m.accuracy) })
    rows.push({ name: 'Precision', value: String(m.precision) })
    rows.push({ name: 'Recall', value: String(m.recall) })
    rows.push({ name: 'F1', value: String(m.f1) })
  } else {
    rows.push({ name: 'R²', value: String(m.r2) })
    rows.push({ name: 'MAE', value: String(m.mae) })
    rows.push({ name: 'RMSE', value: String(m.rmse) })
  }
  return rows
}

function renderCharts() {
  props.results.forEach((r) => {
    const el = chartRefs.get(r.algorithm)
    if (!el) return
    let chart = charts.get(r.algorithm)
    if (!chart) {
      chart = echarts.init(el)
      charts.set(r.algorithm, chart)
    }
    chart.setOption(buildOption(r), true)
  })
}

function buildOption(r: MlAlgorithmResult): echarts.EChartsOption {
  if (props.type === 'clustering' && r.pca?.points?.length) {
    const clusters = [...new Set(r.pca.points.map((p) => p.cluster ?? 0))]
    const series = clusters.map((c) => ({
      name: `簇 ${c}`,
      type: 'scatter' as const,
      data: r.pca!.points.filter((p) => (p.cluster ?? 0) === c).map((p) => [p.x, p.y]),
    }))
    return {
      backgroundColor: 'transparent',
      title: { text: 'PCA 二维聚类可视化', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'item' },
      legend: { bottom: 0 },
      grid: { left: 48, right: 48, top: 40, bottom: 48, containLabel: true },
      xAxis: { name: 'PC1' },
      yAxis: { name: 'PC2' },
      series,
    }
  }
  if (props.type === 'classification' && r.confusion_matrix) {
    const cm = r.confusion_matrix.matrix
    const data: [number, number, number][] = []
    cm.forEach((row, i) => row.forEach((v, j) => data.push([j, i, v])))
    return {
      backgroundColor: 'transparent',
      title: { text: '混淆矩阵', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { position: 'top' },
      grid: { left: 72, right: 48, top: 40, bottom: 56, containLabel: true },
      xAxis: { type: 'category', data: ['预测0', '预测1'] },
      yAxis: { type: 'category', data: ['实际0', '实际1'] },
      visualMap: { min: 0, max: Math.max(...cm.flat()), calculable: true, orient: 'horizontal', left: 'center', bottom: 4 },
      series: [{ type: 'heatmap', data, label: { show: true } }],
    }
  }
  if (props.type === 'regression' && r.feature_importance?.length) {
    const top = r.feature_importance.slice(0, 10)
    return {
      backgroundColor: 'transparent',
      title: { text: '特征重要性', left: 'center', textStyle: { fontSize: 14 } },
      tooltip: { trigger: 'axis' },
      grid: { left: 120, right: 48, top: 40, bottom: 24, containLabel: true },
      xAxis: { type: 'value' },
      yAxis: { type: 'category', data: top.map((f) => f.feature).reverse() },
      series: [{ type: 'bar', data: top.map((f) => f.importance).reverse() }],
    }
  }
  return { title: { text: '暂无图表数据', left: 'center' } }
}

watch(
  () => props.results,
  async () => {
    await nextTick()
    renderCharts()
  },
  { deep: true },
)

onMounted(async () => {
  await nextTick()
  renderCharts()
  window.addEventListener('resize', onResize)
})

function onResize() {
  charts.forEach((c) => c.resize())
}

onUnmounted(() => {
  window.removeEventListener('resize', onResize)
  charts.forEach((c) => c.dispose())
})
</script>

<style scoped>
.result-row {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
}

.result-row h3 {
  margin: 0 0 12px;
  font-size: 14px;
  color: var(--ri-sidebar);
}

.flat-metrics :deep(.el-table__inner-wrapper::before) {
  display: none;
}

.flat-metrics :deep(td.el-table__cell) {
  border-bottom: 1px solid #f0f0f0;
}

.chart-box {
  width: 100%;
  height: 340px;
  min-height: 280px;
}

.insights {
  margin: 12px 0 0;
  padding-left: 18px;
  color: #555;
  font-size: 13px;
  line-height: 1.6;
}
</style>
