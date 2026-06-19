<template>
  <div v-loading="pageLoading" class="cleaning-page ri-workbench">
    <div class="page-top">
      <DatasetStepNav
        :prev-to="`/datasets/${datasetId}`"
        prev-label="返回数据预览"
        :next-to="`/statistics/${datasetId}`"
        next-label="去统计分析"
        :next-disabled="!hasProcessed"
      />
    </div>

    <div class="ri-workbench-body">
      <div class="ri-pane" style="flex: 1">
        <h3 class="ri-pane-title">字段概览</h3>
        <div class="ri-pane-scroll">
          <el-table :data="columns" size="small" class="flat-table">
            <el-table-column prop="column_name" label="字段" min-width="100" />
            <el-table-column prop="data_type" label="类型" width="72" />
            <el-table-column label="缺失" width="72">
              <template #default="{ row }">
                <span v-if="row.missing_count > 0" class="ri-num-warn">
                  {{ row.missing_count }}
                  <span class="ri-tag-warn">缺失</span>
                </span>
                <span v-else>0</span>
              </template>
            </el-table-column>
            <el-table-column label="异常" width="72">
              <template #default="{ row }">
                <span v-if="(row.outlier_union ?? 0) > 0" class="ri-num-warn">
                  {{ row.outlier_union }}
                  <span class="ri-tag-warn">异常</span>
                </span>
                <span v-else>0</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>

      <div class="ri-pane" style="flex: 1.1">
        <h3 class="ri-pane-title">操作配置</h3>
        <div class="ri-pane-scroll panel-body--form">
          <p class="op-desc">{{ currentOpDescription }}</p>

          <el-form label-position="top" class="op-form">
            <el-form-item label="操作类型">
              <el-radio-group v-model="opType" class="op-radio-group">
                <el-radio label="drop_duplicates">去重</el-radio>
                <el-radio label="drop_na_rows">删行</el-radio>
                <el-radio label="fill_na">填值</el-radio>
                <el-radio label="drop_high_missing_cols">删高缺失列</el-radio>
                <el-radio label="convert_type">类型转换</el-radio>
                <el-radio label="drop_outliers">删异常</el-radio>
                <el-radio label="cap_outliers">截断异常</el-radio>
              </el-radio-group>
            </el-form-item>

            <el-form-item v-if="needsColumn" :label="columnLabel">
              <el-select v-model="opColumn" filterable style="width: 100%" :placeholder="selectableColumns.length ? '选择列' : '无可用列'">
                <el-option
                  v-for="c in selectableColumns"
                  :key="c.column_name"
                  :label="columnOptionLabel(c)"
                  :value="c.column_name"
                />
              </el-select>
            </el-form-item>

            <el-form-item v-if="opType === 'fill_na'" label="填充方式">
              <el-select v-model="opMethod" style="width: 100%">
                <el-option label="均值（数值列）" value="mean" />
                <el-option label="中位数（数值列）" value="median" />
                <el-option label="众数" value="mode" />
                <el-option label="指定值" value="constant" />
              </el-select>
            </el-form-item>

            <el-form-item v-if="opType === 'fill_na' && opMethod === 'constant'" label="指定填充值">
              <el-input v-model="fillValue" placeholder="如 0、未知、N/A" />
            </el-form-item>

            <el-form-item v-if="opType === 'drop_high_missing_cols'" label="缺失率阈值">
              <el-slider v-model="missingThreshold" :min="10" :max="90" :format-tooltip="(v: number) => `${v}%`" />
              <span class="threshold-hint">删除缺失率超过 {{ missingThreshold }}% 的列</span>
            </el-form-item>

            <el-form-item v-if="opType === 'convert_type'" label="目标类型">
              <el-select v-model="targetType" style="width: 100%">
                <el-option label="文本 → 数值" value="numeric" />
                <el-option label="文本 → 日期" value="datetime" />
              </el-select>
            </el-form-item>

            <el-form-item v-if="isOutlierOp" label="检测方式">
              <el-select v-model="outlierMethod" style="width: 100%">
                <el-option label="IQR 四分位距" value="iqr" />
                <el-option label="Z-Score" value="zscore" />
                <el-option label="Isolation Forest" value="isolation_forest" />
              </el-select>
            </el-form-item>

            <div class="template-row">
              <el-button class="ri-btn-outline" size="small" @click="showSaveTemplate = true">保存为模板</el-button>
              <el-select
                v-model="selectedTemplateId"
                placeholder="加载模板"
                clearable
                size="small"
                style="flex: 1"
                @change="loadTemplate"
              >
                <el-option v-for="t in templates" :key="t.id" :label="t.name" :value="t.id" />
              </el-select>
            </div>

            <el-button class="ri-btn-outline" size="small" @click="addOperation">加入待执行列表</el-button>
          </el-form>

          <div class="queue">
            <div class="queue-title">待执行列表</div>
            <div v-if="!queue.length" class="queue-placeholder">尚未添加步骤</div>
            <template v-else>
              <div v-for="(op, i) in queue" :key="i" class="queue-item">
                <span>{{ i + 1 }}. {{ formatOp(op) }}</span>
                <el-button type="danger" link size="small" @click="queue.splice(i, 1)">移除</el-button>
              </div>
            </template>
            <el-button
              type="primary"
              class="run-btn"
              size="small"
              :loading="running"
              :disabled="!queue.length"
              @click="runClean"
            >
              执行以上步骤
            </el-button>
          </div>
        </div>
      </div>

      <div class="ri-pane" style="flex: 1">
        <h3 class="ri-pane-title">执行结果</h3>
        <div class="ri-pane-scroll">
          <el-tabs v-model="resultTab" class="result-tabs">
            <el-tab-pane label="本次" name="current">
              <template v-if="lastResult && lastResult.comparison">
                <div v-if="lastResult.operation_labels?.length" class="block">
                  <div class="block-label">已执行</div>
                  <ul class="op-list">
                    <li v-for="(label, i) in lastResult.operation_labels" :key="i">{{ label }}</li>
                  </ul>
                </div>
                <div v-if="lastResult.comparison.original" class="block">
                  <div class="block-label">相对原始文件</div>
                  <el-descriptions :column="1" border size="small">
                    <el-descriptions-item label="行数">{{ lastResult.comparison.original.rows }} → {{ lastResult.comparison.after_run.rows }}</el-descriptions-item>
                    <el-descriptions-item label="缺失">{{ lastResult.comparison.original.missing }} → {{ lastResult.comparison.after_run.missing }}</el-descriptions-item>
                    <el-descriptions-item label="重复">{{ lastResult.comparison.original.duplicates }} → {{ lastResult.comparison.after_run.duplicates }}</el-descriptions-item>
                  </el-descriptions>
                </div>
                <div class="block">
                  <div class="block-label">本次前后</div>
                  <el-descriptions :column="1" border size="small">
                    <el-descriptions-item label="行数">{{ (lastResult.comparison.before_run?.rows ?? lastResult.before_rows) }} → {{ (lastResult.comparison.after_run?.rows ?? lastResult.after_rows) }}</el-descriptions-item>
                    <el-descriptions-item label="缺失">{{ (lastResult.comparison.before_run?.missing ?? lastResult.before_missing) }} → {{ (lastResult.comparison.after_run?.missing ?? lastResult.after_missing) }}</el-descriptions-item>
                    <el-descriptions-item label="质量分">{{ lastResult.comparison.before_quality ?? '—' }} → {{ lastResult.comparison.after_quality ?? '—' }}</el-descriptions-item>
                  </el-descriptions>
                </div>
                <div class="action-row">
                  <el-button type="primary" size="small" @click="handleExport">导出 CSV</el-button>
                </div>
              </template>
              <div v-else class="queue-placeholder">执行清洗后显示结果</div>
            </el-tab-pane>
            <el-tab-pane label="版本" name="versions">
              <div v-if="versions.length" class="version-list">
                <div v-for="v in versions" :key="v.version" class="version-item">
                  <div>
                    <strong>v{{ v.version }}</strong>
                    <el-tag v-if="v.is_current" size="small" type="success">当前</el-tag>
                    <div class="version-meta">{{ v.row_count }} 行 · 质量 {{ v.quality_score }}</div>
                  </div>
                  <el-button
                    v-if="!v.is_current"
                    size="small"
                    link
                    type="primary"
                    @click="doRollback(v.version)"
                  >
                    回滚
                  </el-button>
                </div>
              </div>
              <div v-else class="queue-placeholder">尚无清洗版本</div>
            </el-tab-pane>
            <el-tab-pane label="历史" name="history">
              <el-table v-if="history.length" :data="history" size="small" height="100%">
                <el-table-column label="时间" width="150">
                  <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
                </el-table-column>
                <el-table-column label="操作" min-width="160">
                  <template #default="{ row }">
                    <div v-for="(label, i) in row.operation_labels" :key="i" class="history-op">{{ label }}</div>
                  </template>
                </el-table-column>
                <el-table-column label="行数" width="90">
                  <template #default="{ row }">{{ row.before_rows }}→{{ row.after_rows }}</template>
                </el-table-column>
              </el-table>
              <div v-else class="queue-placeholder">暂无记录</div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>

    <el-dialog v-model="showSaveTemplate" title="保存规则模板" width="400px">
      <el-input v-model="templateName" placeholder="模板名称" />
      <template #footer>
        <el-button @click="showSaveTemplate = false">取消</el-button>
        <el-button type="primary" :disabled="!templateName || !queue.length" @click="doSaveTemplate">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import DatasetStepNav from '@/components/DatasetStepNav.vue'
import { listCleaningTasks, listTemplates, listVersions, rollbackVersion, runCleaning, saveTemplate, applyTemplate, type CleaningOperation, type CleaningTask, type CleaningTemplate, type CleaningVersion } from '@/api/cleaning'
import { getColumns, getDataset, type ColumnInfo } from '@/api/datasets'
import { downloadWithAuth, exportCleanedUrl } from '@/api/exports'
import { useDatasetStore } from '@/stores/dataset'

const route = useRoute()
const datasetId = Number(route.params.id)
const datasetStore = useDatasetStore()

const pageLoading = ref(false)
const running = ref(false)
const hasProcessed = ref(false)
const columns = ref<ColumnInfo[]>([])
const queue = ref<CleaningOperation[]>([])
const history = ref<CleaningTask[]>([])
const versions = ref<CleaningVersion[]>([])
const templates = ref<CleaningTemplate[]>([])
const lastResult = ref<CleaningTask | null>(null)
const resultTab = ref('current')
const opType = ref<CleaningOperation['type']>('drop_duplicates')
const opColumn = ref('')
const opMethod = ref<'mean' | 'median' | 'mode' | 'constant'>('median')
const fillValue = ref('')
const missingThreshold = ref(50)
const targetType = ref<'numeric' | 'datetime'>('numeric')
const outlierMethod = ref<'iqr' | 'zscore' | 'isolation_forest'>('iqr')
const showSaveTemplate = ref(false)
const templateName = ref('')
const selectedTemplateId = ref<number | undefined>()

const needsColumn = computed(() => !['drop_duplicates', 'drop_high_missing_cols'].includes(opType.value))
const isOutlierOp = computed(() => opType.value === 'drop_outliers' || opType.value === 'cap_outliers')
const columnLabel = computed(() => {
  if (opType.value === 'drop_na_rows') return '选择要检查的列'
  if (opType.value === 'convert_type') return '选择要转换的列'
  if (isOutlierOp.value) return '选择数值列'
  return '选择要填充的列'
})

const currentOpDescription = computed(() => {
  if (opType.value === 'drop_duplicates') {
    return '删除内容完全相同的行，只保留一条。'
  }
  if (opType.value === 'drop_na_rows') {
    return '指定列存在空值时，删除整行。'
  }
  if (opType.value === 'drop_high_missing_cols') {
    return '删除缺失率超过阈值的整列，适合清理几乎全空的字段。'
  }
  if (opType.value === 'convert_type') {
    return '将文本列转换为数值或日期，便于统计与建模。'
  }
  if (opType.value === 'drop_outliers') {
    return '删除指定列中被判定为异常值的行。'
  }
  if (opType.value === 'cap_outliers') {
    return '将指定列异常值截断到统计边界内。'
  }
  return '将指定列的空值替换为均值、中位数或众数。'
})

const selectableColumns = computed(() => {
  if (isOutlierOp.value) {
    const numeric = columns.value.filter((c) => c.is_numeric)
    return [...numeric].sort((a, b) => (b.outlier_union ?? 0) - (a.outlier_union ?? 0))
  }
  if (opType.value === 'fill_na' && (opMethod.value === 'mean' || opMethod.value === 'median')) {
    return columns.value.filter((c) => c.is_numeric)
  }
  if (opType.value === 'drop_na_rows' || opType.value === 'fill_na') {
    return columns.value.filter((c) => c.missing_count > 0)
  }
  if (opType.value === 'convert_type') {
    return columns.value.filter((c) => !c.is_numeric && c.data_type !== 'datetime')
  }
  return columns.value
})

function columnOptionLabel(c: ColumnInfo) {
  if (isOutlierOp.value) {
    const n = c.outlier_union ?? 0
    const methodLabels: Record<string, string> = {
      zscore: 'Z',
      iqr: 'IQR',
      isolation_forest: 'IF',
    }
    const method = methodLabels[outlierMethod.value] || 'IQR'
    const methodCount =
      outlierMethod.value === 'zscore'
        ? (c.outlier_zscore ?? 0)
        : outlierMethod.value === 'isolation_forest'
          ? (c.outlier_iforest ?? 0)
          : (c.outlier_iqr ?? 0)
    return `${c.column_name}（${method} 异常 ${methodCount}，合计 ${n}）`
  }
  return `${c.column_name}（缺失 ${c.missing_count}）`
}

function pickDefaultColumn() {
  const list = selectableColumns.value
  if (!list.length) {
    opColumn.value = ''
    return
  }
  if (isOutlierOp.value) {
    const withOutlier = list.find((c) => (c.outlier_union ?? 0) > 0)
    opColumn.value = (withOutlier || list[0]).column_name
    return
  }
  const withMissing = list.find((c) => c.missing_count > 0)
  opColumn.value = (withMissing || list[0]).column_name
}

watch([opType, opMethod, outlierMethod], () => {
  if (opType.value === 'drop_duplicates') return
  if (!selectableColumns.value.some((c) => c.column_name === opColumn.value)) {
    pickDefaultColumn()
  }
})

function formatOp(op: CleaningOperation) {
  if (op.type === 'drop_duplicates') return '删除重复行'
  if (op.type === 'drop_na_rows') return `删除列「${op.column}」空值所在行`
  if (op.type === 'drop_outliers') {
    const m =
      op.method === 'zscore'
        ? 'Z-Score'
        : op.method === 'isolation_forest'
          ? 'Isolation Forest'
          : 'IQR'
    return `删除列「${op.column}」${m}异常行`
  }
  if (op.type === 'cap_outliers') {
    const m =
      op.method === 'zscore'
        ? 'Z-Score'
        : op.method === 'isolation_forest'
          ? 'Isolation Forest'
          : 'IQR'
    return `截断列「${op.column}」${m}异常值`
  }
  if (op.type === 'fill_na') {
    if (op.method === 'constant') {
      return `列「${op.column}」空值填充为「${op.value ?? ''}」`
    }
    const m =
      op.method === 'mean' ? '均值' : op.method === 'median' ? '中位数' : '众数'
    return `列「${op.column}」空值填充为${m}`
  }
  if (op.type === 'drop_high_missing_cols') {
    return `删除缺失率超过 ${Math.round((op.threshold ?? 0.5) * 100)}% 的列`
  }
  if (op.type === 'convert_type') {
    const t = op.target_type === 'datetime' ? '日期' : '数值'
    return `列「${op.column}」转换为${t}`
  }
  return op.type
}

function formatTime(iso: string) {
  if (!iso) return ''
  return new Date(iso).toLocaleString('zh-CN', { hour12: false })
}

function addOperation() {
  if (opType.value === 'drop_duplicates') {
    queue.value.push({ type: 'drop_duplicates' })
    return
  }
  if (opType.value === 'drop_high_missing_cols') {
    queue.value.push({ type: 'drop_high_missing_cols', threshold: missingThreshold.value / 100 })
    return
  }
  if (!opColumn.value && needsColumn.value) {
    ElMessage.warning('请选择列')
    return
  }
  if (opType.value === 'fill_na' && opMethod.value === 'constant' && !fillValue.value.trim()) {
    ElMessage.warning('请输入指定填充值')
    return
  }
  if (opType.value === 'fill_na' && (opMethod.value === 'mean' || opMethod.value === 'median')) {
    const col = columns.value.find((c) => c.column_name === opColumn.value)
    if (!col?.is_numeric) {
      ElMessage.warning('均值/中位数仅适用于数值列')
      return
    }
  }
  if (isOutlierOp.value) {
    const col = columns.value.find((c) => c.column_name === opColumn.value)
    if (!col?.is_numeric) {
      ElMessage.warning('异常值处理仅适用于数值列')
      return
    }
    queue.value.push({ type: opType.value, column: opColumn.value, method: outlierMethod.value })
  } else if (opType.value === 'drop_na_rows') {
    queue.value.push({ type: 'drop_na_rows', column: opColumn.value })
  } else if (opType.value === 'convert_type') {
    queue.value.push({ type: 'convert_type', column: opColumn.value, target_type: targetType.value })
  } else if (opType.value === 'fill_na' && opMethod.value === 'constant') {
    const raw = fillValue.value.trim()
    const num = Number(raw)
    queue.value.push({
      type: 'fill_na',
      column: opColumn.value,
      method: 'constant',
      value: Number.isFinite(num) && raw !== '' ? num : raw,
    })
  } else {
    queue.value.push({ type: 'fill_na', column: opColumn.value, method: opMethod.value })
  }
}

async function refreshPageData() {
  const dsRes = await getDataset(datasetId)
  hasProcessed.value = dsRes.data.data.has_processed
  const colSource = hasProcessed.value ? 'processed' : 'original'
  const [colRes, taskRes, verRes, tplRes] = await Promise.all([
    getColumns(datasetId, colSource),
    listCleaningTasks(datasetId),
    listVersions(datasetId),
    listTemplates(),
  ])
  columns.value = colRes.data.data
  history.value = taskRes.data.data
  versions.value = verRes.data.data
  templates.value = tplRes.data.data
  pickDefaultColumn()
}

async function doRollback(version: number) {
  await rollbackVersion(datasetId, version)
  ElMessage.success(`已回滚到 v${version}`)
  await refreshPageData()
}

async function doSaveTemplate() {
  if (!queue.value.length || !templateName.value) return
  await saveTemplate(templateName.value, [...queue.value])
  ElMessage.success('模板已保存')
  showSaveTemplate.value = false
  templateName.value = ''
  const res = await listTemplates()
  templates.value = res.data.data
}

async function loadTemplate(id: number | undefined) {
  if (!id) return
  const res = await applyTemplate(id)
  queue.value = [...res.data.data.operations]
  selectedTemplateId.value = undefined
  ElMessage.success('模板已加载')
}

async function runClean() {
  if (!queue.value.length) return
  running.value = true
  try {
    const res = await runCleaning(datasetId, [...queue.value])
    lastResult.value = res.data.data
    resultTab.value = 'current'
    ElMessage.success('清洗完成')
    queue.value = []
    await refreshPageData()
  } finally {
    running.value = false
  }
}

function handleExport() {
  downloadWithAuth(exportCleanedUrl(datasetId), 'cleaned.csv')
}

onMounted(async () => {
  pageLoading.value = true
  try {
    datasetStore.setCurrentId(datasetId)
    await refreshPageData()
    if (history.value.length) {
      lastResult.value = history.value[0]
    }
  } finally {
    pageLoading.value = false
  }
})
</script>

<style scoped>
.cleaning-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 8px;
  flex-shrink: 0;
}

.data-safety-hint {
  margin-top: 10px;
}

.panel-body--form {
  display: flex;
  flex-direction: column;
}

.op-desc {
  margin: 0 0 12px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--ri-text-muted);
  flex-shrink: 0;
}

.op-form {
  flex-shrink: 0;
}

.op-form :deep(.el-form-item) {
  margin-bottom: 12px;
}

.op-radio-group {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.queue {
  margin-top: auto;
  padding-top: 12px;
  border-top: 1px solid var(--ri-border);
  flex-shrink: 0;
}

.queue-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--ri-sidebar);
  margin-bottom: 6px;
}

.queue-placeholder {
  font-size: 12px;
  color: var(--ri-text-muted);
  padding: 8px 0;
}

.queue-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  padding: 4px 0;
}

.run-btn {
  margin-top: 8px;
  width: 100%;
}

.result-tabs {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.result-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow: auto;
}

.block {
  margin-bottom: 12px;
}

.block-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--ri-sidebar);
  margin-bottom: 6px;
}

.op-list {
  margin: 0;
  padding-left: 16px;
  font-size: 12px;
  line-height: 1.6;
}

.action-row {
  margin-top: 8px;
}

.threshold-hint {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: var(--ri-text-muted);
}

.flat-table :deep(.el-table__inner-wrapper::before) {
  display: none;
}

.history-op {
  font-size: 11px;
  line-height: 1.4;
}

.template-row {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.version-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.version-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px dashed var(--ri-border);
  font-size: 13px;
}

.version-meta {
  font-size: 12px;
  color: var(--ri-text-muted);
}

@media (max-width: 992px) {
  .cleaning-page {
    height: auto;
    overflow: visible;
  }

  .ri-workbench-body {
    flex-direction: column;
    overflow: visible;
  }

  .ri-pane {
    min-height: 280px;
    border-right: none;
    border-bottom: 1px solid var(--ri-divider);
  }
}
</style>
