<template>
  <div class="export-page ri-workbench">
    <RiAsyncState :loading="pageLoading" :retry="loadPage">
      <div class="ri-workbench-body">
        <div class="ri-pane config-pane">
          <h3 class="ri-pane-title">数据集</h3>
          <el-select
            v-model="datasetId"
            filterable
            placeholder="选择数据集"
            style="width: 100%"
            @change="onDatasetChange"
          >
            <el-option
              v-for="ds in datasets"
              :key="ds.id"
              :label="ds.dataset_name"
              :value="ds.id"
            />
          </el-select>

          <template v-if="selected">
            <div class="summary-block">
              <div class="summary-row">
                <span>规模</span>
                <strong>{{ selected.row_count }} 行 · {{ selected.column_count }} 列</strong>
              </div>
              <div class="summary-row">
                <span>清洗</span>
                <strong>{{ selected.has_processed ? '已清洗' : '未清洗' }}</strong>
              </div>
              <div class="summary-row">
                <span>ML 任务</span>
                <strong>{{ mlTasks.length }}</strong>
              </div>
              <div class="summary-row">
                <span>已保存图表</span>
                <strong>{{ charts.length }}</strong>
              </div>
            </div>
          </template>
        </div>

        <div class="ri-pane action-pane">
          <h3 class="ri-pane-title">导出操作</h3>
          <RiAsyncState :empty="!datasetId" empty-text="请先选择数据集">
            <div class="action-grid">
              <div class="action-group">
                <div class="group-label">经营分析报告</div>
                <el-button type="primary" :loading="busy === 'html'" @click="dlHtml">
                  生成 HTML 报告
                </el-button>
                <el-button type="primary" :loading="busy === 'pdf'" @click="dlPdf">
                  下载 PDF 报告
                </el-button>
              </div>
              <div class="action-group">
                <div class="group-label">数据文件</div>
                <el-button class="ri-btn-outline" :loading="busy === 'csv'" @click="dlCleanedCsv">
                  清洗后 CSV
                </el-button>
                <el-button
                  class="ri-btn-outline"
                  :disabled="!selected?.has_processed"
                  :loading="busy === 'xlsx'"
                  @click="dlCleanedXlsx"
                >
                  清洗后 Excel
                </el-button>
              </div>
              <div class="action-group">
                <div class="group-label">机器学习</div>
                <el-select v-model="taskId" placeholder="选择 ML 任务" style="width: 100%">
                  <el-option
                    v-for="t in mlTasks"
                    :key="t.id"
                    :label="`${t.task_name} (${t.algorithm})`"
                    :value="t.id"
                  />
                </el-select>
                <el-button
                  class="ri-btn-outline"
                  :disabled="!taskId"
                  :loading="busy === 'ml'"
                  @click="dlMl"
                >
                  导出 ML Excel
                </el-button>
              </div>
              <div class="action-group">
                <div class="group-label">图表</div>
                <el-select v-model="chartId" placeholder="选择已保存图表" style="width: 100%">
                  <el-option
                    v-for="c in charts"
                    :key="c.id"
                    :label="c.chart_name"
                    :value="c.id"
                  />
                </el-select>
                <el-button
                  class="ri-btn-outline"
                  :disabled="!chartId"
                  :loading="busy === 'chart'"
                  @click="dlChart"
                >
                  导出图表 PNG
                </el-button>
              </div>
            </div>
          </RiAsyncState>

          <h3 class="ri-pane-title section-gap">导出历史</h3>
          <div class="ri-table-flat records-wrap">
            <el-table :data="records" size="small" class="flat-table">
              <el-table-column label="时间" width="160">
                <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
              </el-table-column>
              <el-table-column label="类型" width="120">
                <template #default="{ row }">{{ exportTypeLabel(row.export_type) }}</template>
              </el-table-column>
              <el-table-column prop="file_path" label="文件" min-width="200" show-overflow-tooltip />
            </el-table>
            <el-empty v-if="!records.length" description="暂无导出记录" :image-size="48" />
          </div>
        </div>
      </div>
    </RiAsyncState>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import RiAsyncState from '@/components/RiAsyncState.vue'
import { listCharts, type ChartSummary } from '@/api/charts'
import { listDatasets, type DatasetSummary } from '@/api/datasets'
import {
  downloadWithAuth,
  exportAnalysisUrl,
  exportChartUrl,
  exportCleanedUrl,
  exportCleanedXlsxUrl,
  exportHtmlReportUrl,
  exportPdfReportUrl,
  exportTypeLabel,
  listExportRecords,
  type ExportRecord,
} from '@/api/exports'
import { listMlTasks, type AnalysisTaskSummary } from '@/api/ml'

const pageLoading = ref(true)
const busy = ref('')
const datasets = ref<DatasetSummary[]>([])
const datasetId = ref<number | undefined>()
const mlTasks = ref<AnalysisTaskSummary[]>([])
const charts = ref<ChartSummary[]>([])
const records = ref<ExportRecord[]>([])
const taskId = ref<number | undefined>()
const chartId = ref<number | undefined>()

const selected = computed(() => datasets.value.find((d) => d.id === datasetId.value))

function formatTime(iso: string) {
  if (!iso) return ''
  return new Date(iso).toLocaleString('zh-CN', { hour12: false })
}

async function loadRecords() {
  if (!datasetId.value) {
    records.value = []
    return
  }
  const res = await listExportRecords(datasetId.value)
  records.value = res.data.data
}

async function onDatasetChange() {
  if (!datasetId.value) return
  taskId.value = undefined
  chartId.value = undefined
  const [mlRes, chartRes] = await Promise.all([
    listMlTasks(datasetId.value),
    listCharts(datasetId.value),
  ])
  mlTasks.value = mlRes.data.data
  charts.value = chartRes.data.data
  if (mlTasks.value.length) taskId.value = mlTasks.value[0].id
  if (charts.value.length) chartId.value = charts.value[0].id
  await loadRecords()
}

async function loadPage() {
  pageLoading.value = true
  try {
    const res = await listDatasets()
    datasets.value = res.data.data
    if (datasets.value.length && !datasetId.value) {
      datasetId.value = datasets.value[0].id
      await onDatasetChange()
    }
  } finally {
    pageLoading.value = false
  }
}

async function runDownload(key: string, url: string, filename: string) {
  if (!datasetId.value) return
  busy.value = key
  try {
    await downloadWithAuth(url, filename)
    ElMessage.success('下载已开始')
    await loadRecords()
  } catch (e) {
    ElMessage.error(e instanceof Error ? e.message : '下载失败')
  } finally {
    busy.value = ''
  }
}

function dlHtml() {
  if (!datasetId.value) return
  runDownload('html', exportHtmlReportUrl(datasetId.value), 'report.html')
}

function dlPdf() {
  if (!datasetId.value) return
  runDownload('pdf', exportPdfReportUrl(datasetId.value), 'report.pdf')
}

function dlCleanedCsv() {
  if (!datasetId.value) return
  runDownload('csv', exportCleanedUrl(datasetId.value), 'cleaned.csv')
}

function dlCleanedXlsx() {
  if (!datasetId.value) return
  runDownload('xlsx', exportCleanedXlsxUrl(datasetId.value), 'cleaned.xlsx')
}

function dlMl() {
  if (!taskId.value) return
  runDownload('ml', exportAnalysisUrl(taskId.value), `analysis_${taskId.value}.xlsx`)
}

function dlChart() {
  if (!chartId.value) return
  runDownload('chart', exportChartUrl(chartId.value), `chart_${chartId.value}.png`)
}

watch(datasetId, (id) => {
  if (id) onDatasetChange()
})

onMounted(loadPage)
</script>

<style scoped>
.export-page {
  height: 100%;
  overflow: hidden;
}

.config-pane {
  flex: 0 0 280px;
}

.action-pane {
  flex: 1;
  overflow: auto;
}

.summary-block {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 13px;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  color: var(--ri-text-muted);
}

.summary-row strong {
  color: var(--ri-text);
}

.action-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 8px;
}

.action-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.group-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--ri-sidebar);
}

.section-gap {
  margin-top: 20px;
}

.records-wrap {
  min-height: 120px;
}

.flat-table :deep(.el-table__inner-wrapper::before) {
  display: none;
}

@media (max-width: 900px) {
  .ri-workbench-body {
    flex-direction: column;
  }

  .action-grid {
    grid-template-columns: 1fr;
  }
}
</style>
