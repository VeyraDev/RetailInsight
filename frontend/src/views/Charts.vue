<template>
  <div v-loading="!ready" class="charts-page ri-workbench">
    <div class="page-top">
      <DatasetStepNav
        v-if="ready"
        :prev-to="`/ml/${datasetId}`"
        prev-label="返回机器学习"
      />
    </div>

    <div v-if="ready" class="ri-workbench-body">
      <div class="ri-pane config-pane">
        <h3 class="ri-pane-title">业务模板</h3>
        <div class="template-grid">
          <div
            v-for="t in templates"
            :key="t.id"
            class="template-card"
            :class="{ active: selectedTemplate === t.id }"
            @click="selectTemplate(t)"
          >
            <strong>{{ t.name }}</strong>
            <span>{{ t.description }}</span>
          </div>
        </div>

        <h3 class="ri-pane-title section-gap">自定义配置</h3>
        <el-form label-position="top" size="small">
          <el-form-item label="数据源">
            <el-radio-group v-model="form.source" @change="onCustomConfigChange">
              <el-radio label="original">原始</el-radio>
              <el-radio label="processed" :disabled="!hasProcessed">清洗后</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="图表类型">
            <el-select v-model="form.chart_type" style="width: 100%" @change="onCustomConfigChange">
              <el-option label="柱状图" value="bar" />
              <el-option label="折线图" value="line" />
              <el-option label="饼图" value="pie" />
              <el-option label="散点图" value="scatter" />
              <el-option label="箱线图" value="box" />
              <el-option label="直方图" value="histogram" />
              <el-option label="热力图" value="heatmap" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="form.chart_type !== 'heatmap' && !isHistogram" label="X/分组列">
            <el-select v-model="form.group_column" filterable style="width: 100%" @change="onCustomConfigChange">
              <el-option v-for="c in columns" :key="c" :label="c" :value="c" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="needsY" :label="isHistogram ? '数值列' : 'Y/数值列'">
            <el-select v-model="form.value_column" filterable clearable style="width: 100%" @change="onCustomConfigChange">
              <el-option v-for="c in numericColumns" :key="c" :label="c" :value="c" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="showAgg" label="聚合">
            <el-select v-model="form.agg" style="width: 100%" @change="onCustomConfigChange">
              <el-option label="求和" value="sum" />
              <el-option label="均值" value="mean" />
              <el-option label="计数" value="count" />
            </el-select>
          </el-form-item>
        </el-form>

        <div class="action-row">
          <el-button type="primary" :loading="loading" @click="renderChart()">刷新图表</el-button>
          <el-button class="ri-btn-outline" @click="applyPreset">推荐配置</el-button>
          <el-button class="ri-btn-outline" :disabled="!chartData" @click="openSave">保存图表</el-button>
        </div>

        <h3 class="ri-pane-title section-gap">已保存图表</h3>
        <el-empty v-if="!savedCharts.length" description="暂无" :image-size="40" />
        <div v-for="c in savedCharts" :key="c.id" class="saved-item">
          <span @click="loadSaved(c.id)">{{ c.chart_name }}</span>
          <el-button type="danger" link size="small" @click="removeSaved(c.id)">删除</el-button>
        </div>
      </div>

      <div v-loading="loading" class="ri-pane chart-pane">
        <div v-if="error" class="error-wrap">
          <WorkbenchEmpty :text="error" />
          <el-button class="ri-btn-outline" @click="renderChart()">重试</el-button>
        </div>
        <div v-else-if="!chartData" class="chart-canvas">
          <WorkbenchEmpty text="选择模板或配置后刷新图表" @action="renderChart()" />
        </div>
        <div v-else ref="chartRef" class="chart-container" />
      </div>
    </div>

    <el-dialog v-model="saveVisible" title="保存图表" width="400px">
      <el-input v-model="saveName" placeholder="图表名称" />
      <template #footer>
        <el-button @click="saveVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onUnmounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import {
  deleteChart,
  generateChart,
  getChart,
  listChartTemplates,
  listCharts,
  saveChart,
  type ChartData,
  type ChartTemplate,
} from '@/api/charts'
import DatasetStepNav from '@/components/DatasetStepNav.vue'
import WorkbenchEmpty from '@/components/WorkbenchEmpty.vue'
import { useDatasetRouteId } from '@/composables/useDatasetRouteId'
import { getColumns, type ColumnInfo } from '@/api/datasets'

const { datasetId, hasProcessed, ready } = useDatasetRouteId()

const chartRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null
let debounceTimer: ReturnType<typeof setTimeout> | null = null
let resizeObserver: ResizeObserver | null = null

const loading = ref(false)
const saving = ref(false)
const error = ref('')
const columnInfos = ref<ColumnInfo[]>([])
const templates = ref<ChartTemplate[]>([])
const selectedTemplate = ref<string | null>(null)
const chartData = ref<ChartData | null>(null)
const savedCharts = ref<{ id: number; chart_name: string }[]>([])
const saveVisible = ref(false)
const saveName = ref('')

const form = reactive({
  chart_type: 'bar' as string,
  source: 'original' as 'original' | 'processed',
  group_column: 'Region',
  value_column: 'Sales',
  agg: 'sum' as 'sum' | 'mean' | 'count' | 'max' | 'min' | 'none',
})

const columns = computed(() => columnInfos.value.map((c) => c.column_name))
const numericColumns = computed(() => columnInfos.value.filter((c) => c.is_numeric).map((c) => c.column_name))
const needsY = computed(() => !['heatmap'].includes(form.chart_type))
const showAgg = computed(() => ['bar', 'line', 'pie'].includes(form.chart_type))
const isHistogram = computed(() => form.chart_type === 'histogram')

watch(hasProcessed, (v) => {
  form.source = v ? 'processed' : 'original'
})

function applyPreset() {
  selectedTemplate.value = 'region_bar'
  form.chart_type = 'bar'
  form.source = hasProcessed.value ? 'processed' : 'original'
  form.group_column = columns.value.includes('Region') ? 'Region' : columns.value[0] || ''
  form.value_column = columns.value.includes('Sales') ? 'Sales' : numericColumns.value[0] || ''
  form.agg = 'sum'
  debouncedRender()
}

function onCustomConfigChange() {
  selectedTemplate.value = null
  debouncedRender()
}

function selectTemplate(t: ChartTemplate) {
  selectedTemplate.value = t.id
  form.chart_type = t.chart_type
  form.group_column = t.x_column || form.group_column
  form.value_column = t.y_column || form.value_column
  form.agg = (t.agg as typeof form.agg) || 'sum'
  debouncedRender(true, t.id)
}

function debouncedRender(useTemplate = false, templateId?: string) {
  if (debounceTimer) clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => renderChart(useTemplate, templateId), 600)
}

function buildOption(data: ChartData): echarts.EChartsOption {
  const colors = ['#C17A3A', '#2D5A3D', '#5A7D5A', '#8B6B4A', '#A0522D']
  const titleBase = { left: 'center' as const, textStyle: { color: '#2D5A3D', fontSize: 16 } }
  const categoryCount = data.categories.length
  const useZoom = categoryCount > 8 || (data.chart_type === 'line' && categoryCount > 6)
  const zoomBottom = 12
  const zoomHeight = 22
  const gridBottom = useZoom ? zoomBottom + zoomHeight + 40 : 56
  const dataZoom = useZoom
    ? [{
        type: 'slider' as const,
        start: 0,
        end: Math.min(100, (12 / Math.max(categoryCount, 1)) * 100),
        bottom: zoomBottom,
        height: zoomHeight,
        borderColor: '#c5d9c8',
        fillerColor: 'rgba(45, 90, 61, 0.12)',
        handleStyle: { color: '#2D5A3D' },
        moveHandleStyle: { color: '#5A7D5A' },
        textStyle: { color: '#6b6b6b' },
      }]
    : undefined

  if (data.chart_type === 'heatmap' && data.matrix && data.labels) {
    return {
      backgroundColor: 'transparent',
      title: { text: data.title, left: 'center', textStyle: { color: '#2D5A3D', fontSize: 16 } },
      tooltip: { position: 'top' },
      grid: { left: 72, right: 48, top: 48, bottom: 88, containLabel: true },
      xAxis: { type: 'category', data: data.labels, splitArea: { show: true }, axisLabel: { interval: 0, rotate: 30 } },
      yAxis: { type: 'category', data: data.labels, splitArea: { show: true } },
      visualMap: { min: -1, max: 1, calculable: true, orient: 'horizontal', left: 'center', bottom: 8 },
      series: [{
        type: 'heatmap',
        data: data.matrix.flatMap((row, i) => row.map((v, j) => [j, i, v])),
        label: { show: true, fontSize: 10 },
      }],
    }
  }
  if (data.chart_type === 'pie') {
    const pieData = data.categories.map((c, i) => ({
      name: c,
      value: (data.series[0]?.data as number[])?.[i] ?? 0,
    }))
    return {
      backgroundColor: 'transparent',
      color: colors,
      title: { text: data.title, ...titleBase },
      tooltip: { trigger: 'item', formatter: '{b}<br/>{c} ({d}%)' },
      legend: { orient: 'vertical', left: 8, top: 'middle', type: 'scroll' },
      series: [{
        type: 'pie',
        radius: ['36%', '58%'],
        center: ['58%', '52%'],
        data: pieData,
        label: {
          show: true,
          formatter: '{b}\n{d}%',
          color: '#2c2c2c',
          fontSize: 11,
        },
        labelLine: { length: 10, length2: 6 },
        emphasis: {
          label: { show: true, fontSize: 12, fontWeight: 'bold' },
        },
      }],
    }
  }
  if (data.chart_type === 'scatter') {
    const pts = (data.series[0]?.data as number[][]) || []
    return {
      backgroundColor: 'transparent',
      title: { text: data.title, ...titleBase },
      tooltip: { trigger: 'item' },
      grid: { left: 48, right: 56, top: 56, bottom: 52, containLabel: true },
      xAxis: {
        type: 'value',
        name: data.x_axis_name,
        nameLocation: 'middle',
        nameGap: 32,
        scale: true,
        axisLabel: { hideOverlap: true },
      },
      yAxis: {
        type: 'value',
        name: data.y_axis_name,
        nameGap: 14,
        scale: true,
      },
      series: [{ type: 'scatter', data: pts, symbolSize: 7, itemStyle: { color: '#C17A3A' } }],
    }
  }
  if (data.chart_type === 'box') {
    return {
      backgroundColor: 'transparent',
      title: { text: data.title, left: 'center', textStyle: { color: '#2D5A3D', fontSize: 16 } },
      tooltip: { trigger: 'item' },
      grid: { left: 56, right: 48, top: 48, bottom: 56, containLabel: true },
      xAxis: { type: 'category', data: data.categories, axisLabel: { interval: 0, rotate: 25 } },
      yAxis: { name: data.y_axis_name },
      series: data.series.map((s) => ({
        name: s.name,
        type: 'boxplot',
        data: [s.data as number[]],
      })),
    }
  }
  if (data.chart_type === 'histogram') {
    const rotateLabels = categoryCount > 6
    return {
      backgroundColor: 'transparent',
      color: colors,
      title: { text: data.title, ...titleBase },
      tooltip: { trigger: 'axis' },
      grid: { left: 56, right: 48, top: 56, bottom: rotateLabels ? 72 : 56, containLabel: true },
      xAxis: {
        type: 'category',
        data: data.categories,
        name: data.x_axis_name,
        axisLabel: { rotate: rotateLabels ? 35 : 0, interval: rotateLabels ? 'auto' : 0 },
      },
      yAxis: { type: 'value', name: data.y_axis_name || '频数' },
      series: [{
        name: data.series[0]?.name || '频数',
        type: 'bar',
        data: data.series[0]?.data as number[],
        itemStyle: { color: '#2D5A3D' },
      }],
    }
  }
  const rotateLabels = categoryCount > 6
  return {
    backgroundColor: 'transparent',
    color: colors,
    title: { text: data.title, ...titleBase },
    tooltip: { trigger: 'axis' },
    legend: useZoom
      ? { top: 36, right: 16, type: 'scroll' }
      : { bottom: 8, type: 'scroll' },
    grid: { left: 56, right: 48, top: 56, bottom: gridBottom, containLabel: true },
    dataZoom,
    xAxis: {
      type: 'category',
      data: data.categories,
      name: data.x_axis_name,
      nameLocation: 'middle',
      nameGap: rotateLabels ? 36 : 28,
      axisLabel: { rotate: rotateLabels ? 35 : 0, interval: rotateLabels ? 'auto' : 0, margin: 10, hideOverlap: true },
    },
    yAxis: { type: 'value', name: data.y_axis_name, nameGap: 12 },
    series: data.series.map((s) => ({
      name: s.name,
      type: data.chart_type === 'line' ? 'line' : 'bar',
      data: s.data as number[],
      smooth: data.chart_type === 'line',
    })),
  }
}

async function renderChart(useTemplate = false, templateId?: string) {
  if (!datasetId.value) return
  loading.value = true
  error.value = ''
  try {
    const tid = useTemplate ? (templateId ?? selectedTemplate.value) : null
    const params: Parameters<typeof generateChart>[0] = {
      dataset_id: datasetId.value,
      source: form.source,
      chart_type: form.chart_type,
      agg: form.agg,
    }
    if (tid) {
      params.template_id = tid
      params.group_column = form.group_column
      params.value_column = form.value_column
      params.x_column = form.group_column
      params.y_column = form.value_column
    } else {
      params.group_column = form.group_column
      params.value_column = form.value_column
      params.x_column = form.group_column
      params.y_column = form.value_column
    }
    const res = await generateChart(params)
    const nextType = res.data.data.chart_type
    chartData.value = res.data.data
    await nextTick()
    if (!chartRef.value) return
    if (chart && chartData.value?.chart_type !== nextType) {
      chart.dispose()
      chart = null
    }
    if (!chart) chart = echarts.init(chartRef.value)
    chart.setOption(buildOption(res.data.data), true)
    chart.resize()
    bindResize()
  } catch {
    chartData.value = null
    error.value = '图表生成失败，请检查字段或先完成清洗'
  } finally {
    loading.value = false
  }
}

function openSave() {
  saveName.value = chartData.value?.title || '我的图表'
  saveVisible.value = true
}

async function confirmSave() {
  if (!chartData.value || !saveName.value.trim() || !datasetId.value) return
  saving.value = true
  try {
    await saveChart(
      datasetId.value,
      saveName.value.trim(),
      chartData.value.chart_type,
      {
        source: form.source,
        x_column: form.group_column,
        y_column: form.value_column,
        agg: form.agg,
        template_id: selectedTemplate.value,
      },
      chartData.value,
    )
    ElMessage.success('图表已保存')
    saveVisible.value = false
    await loadSavedList()
  } finally {
    saving.value = false
  }
}

async function loadSavedList() {
  if (!datasetId.value) return
  const res = await listCharts(datasetId.value)
  savedCharts.value = res.data.data
}

async function loadSaved(id: number) {
  loading.value = true
  try {
    const res = await getChart(id)
    chartData.value = res.data.data.chart_data
    error.value = ''
    await nextTick()
    if (chartData.value && chartRef.value) {
      if (!chart) chart = echarts.init(chartRef.value)
      chart.setOption(buildOption(chartData.value), true)
      chart.resize()
      bindResize()
    }
    ElMessage.success('已加载图表')
  } finally {
    loading.value = false
  }
}

async function removeSaved(id: number) {
  await deleteChart(id)
  ElMessage.success('已删除')
  await loadSavedList()
}

function bindResize() {
  resizeObserver?.disconnect()
  if (!chartRef.value) return
  resizeObserver = new ResizeObserver(() => chart?.resize())
  resizeObserver.observe(chartRef.value)
  window.addEventListener('resize', onResize)
}

function onResize() {
  chart?.resize()
}

watch(ready, async (v) => {
  if (!v || !datasetId.value) return
  const [colRes, tplRes] = await Promise.all([getColumns(datasetId.value), listChartTemplates()])
  columnInfos.value = colRes.data.data
  templates.value = tplRes.data.data
  applyPreset()
  await loadSavedList()
})

onUnmounted(() => {
  if (debounceTimer) clearTimeout(debounceTimer)
  resizeObserver?.disconnect()
  window.removeEventListener('resize', onResize)
  chart?.dispose()
})
</script>

<style scoped>
.charts-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.config-pane {
  flex: 0 0 300px;
  overflow-y: auto;
}

.section-gap {
  margin-top: 16px;
}

.template-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 160px;
  overflow-y: auto;
}

.template-card {
  padding: 8px 10px;
  border: 1px solid var(--ri-border);
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 12px;
  background: transparent;
}

.template-card strong {
  font-size: 13px;
}

.template-card span {
  color: var(--ri-text-muted);
}

.template-card.active {
  border-color: var(--ri-sidebar);
  background: var(--ri-primary-light);
}

.action-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0;
}

.saved-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
}

.saved-item span {
  cursor: pointer;
  color: var(--ri-sidebar);
}

.chart-pane {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 8px 12px;
}

.chart-canvas,
.error-wrap {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 0;
}

.chart-container {
  flex: 1;
  width: 100%;
  min-height: 0;
}

@media (max-width: 992px) {
  .ri-workbench-body {
    flex-direction: column;
    overflow: auto;
  }

  .config-pane {
    flex: none;
    border-right: none;
    border-bottom: 1px solid var(--ri-divider);
  }

  .chart-pane {
    min-height: 360px;
  }
}
</style>
