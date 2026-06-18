<template>
  <div v-loading="loading" class="quality-page ri-workbench">
    <div class="page-top">
      <DatasetStepNav
        :prev-to="`/datasets/${datasetId}`"
        prev-label="返回预览"
        :next-to="`/cleaning/${datasetId}`"
        next-label="去清洗"
      />
    </div>

    <div class="toolbar">
      <el-radio-group v-model="source" @change="loadReport">
        <el-radio-button label="original">原始数据</el-radio-button>
        <el-radio-button label="processed" :disabled="!hasProcessed">清洗后</el-radio-button>
      </el-radio-group>
      <el-button type="primary" :loading="loading" @click="recheck">重新检测</el-button>
    </div>

    <div v-if="report" class="ri-stats-inline">
      <span>行数 <strong>{{ report.row_count }}</strong></span>
      <span>缺失 <strong :class="{ 'ri-num-warn': report.missing_count > 0 }">{{ report.missing_count }}</strong></span>
      <span>重复 <strong :class="{ 'ri-num-warn': report.duplicate_count > 0 }">{{ report.duplicate_count }}</strong></span>
      <span>异常 <strong :class="{ 'ri-num-warn': report.outlier_count > 0 }">{{ report.outlier_count }}</strong></span>
    </div>

    <div v-if="report" class="ri-workbench-body">
      <div class="ri-pane" style="flex: 1.4">
        <div class="ri-pane-title-row">
          <h3 class="ri-pane-title">字段问题排行</h3>
          <QualityGauge :score="report.quality_score" />
        </div>
        <div class="ri-pane-scroll">
          <el-table :data="report.column_issues" size="small" class="flat-table">
            <el-table-column prop="column_name" label="字段" min-width="100" />
            <el-table-column label="缺失" width="72">
              <template #default="{ row }">
                <span v-if="row.missing_count > 0" class="ri-num-warn">
                  {{ row.missing_count }}
                  <span class="ri-tag-warn">缺失</span>
                </span>
                <span v-else>0</span>
              </template>
            </el-table-column>
            <el-table-column label="IQR异常" width="88">
              <template #default="{ row }">
                <span v-if="row.outlier_iqr > 0" class="ri-num-warn">
                  {{ row.outlier_iqr }}
                  <span class="ri-tag-warn">异常</span>
                </span>
                <span v-else>0</span>
              </template>
            </el-table-column>
            <el-table-column label="Z异常" width="80">
              <template #default="{ row }">
                <span v-if="row.outlier_zscore > 0" class="ri-num-warn">{{ row.outlier_zscore }}</span>
                <span v-else>0</span>
              </template>
            </el-table-column>
            <el-table-column label="IF异常" width="80">
              <template #default="{ row }">
                <span v-if="(row.outlier_iforest ?? 0) > 0" class="ri-num-warn">{{ row.outlier_iforest }}</span>
                <span v-else>0</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>

      <div class="ri-pane" style="flex: 0.8">
        <h3 class="ri-pane-title">清洗建议</h3>
        <div class="ri-pane-scroll tips-list">
          <ul v-if="report.suggestions.length">
            <li v-for="(tip, i) in report.suggestions" :key="i">{{ tip }}</li>
          </ul>
          <p v-else class="empty-tip">暂无建议</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import DatasetStepNav from '@/components/DatasetStepNav.vue'
import QualityGauge from '@/components/QualityGauge.vue'
import { getDataset } from '@/api/datasets'
import { checkQuality, getQuality, type QualityReport } from '@/api/quality'
import { useDatasetStore } from '@/stores/dataset'

const route = useRoute()
const datasetId = Number(route.params.id)
const datasetStore = useDatasetStore()

const loading = ref(false)
const source = ref<'original' | 'processed'>('original')
const hasProcessed = ref(false)
const report = ref<QualityReport | null>(null)

async function loadReport() {
  loading.value = true
  try {
    const res = await getQuality(datasetId, source.value)
    report.value = res.data.data
  } finally {
    loading.value = false
  }
}

async function recheck() {
  loading.value = true
  try {
    const res = await checkQuality(datasetId, source.value)
    report.value = res.data.data
    ElMessage.success('检测完成')
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  datasetStore.setCurrentId(datasetId)
  const ds = await getDataset(datasetId)
  hasProcessed.value = ds.data.data.has_processed
  await loadReport()
})
</script>

<style scoped>
.quality-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.toolbar {
  display: flex;
  gap: 12px;
  padding-bottom: 8px;
  flex-shrink: 0;
}

.tips-list ul {
  margin: 0;
  padding-left: 18px;
  font-size: 13px;
  line-height: 1.75;
  color: var(--ri-text);
}

.empty-tip {
  color: var(--ri-text-muted);
  font-size: 13px;
  margin: 0;
}

.flat-table :deep(.el-table__inner-wrapper::before) {
  display: none;
}
</style>
