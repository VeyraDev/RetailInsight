<template>
  <div v-loading="loading" class="detail-page">
    <template v-if="detail">
      <div class="page-header page-header--split">
        <p class="dataset-meta">
          {{ detail.row_count }} 行 · {{ detail.column_count }} 列 · 缺失 {{ detail.missing_count }} ·
          重复 {{ detail.duplicate_count }}
        </p>
        <div class="header-actions">
          <DatasetStepNav
            prev-to="/datasets"
            prev-label="返回列表"
            :next-to="`/cleaning/${datasetId}`"
            next-label="数据清洗"
          />
          <el-space wrap>
            <el-radio-group v-model="source" @change="loadPreview(1)">
              <el-radio-button label="original">原始数据</el-radio-button>
              <el-radio-button label="processed" :disabled="!detail.has_processed">清洗后</el-radio-button>
            </el-radio-group>
            <el-button class="ri-btn-outline" @click="handleExportOriginal">下载原始</el-button>
            <el-button type="primary" :disabled="!detail.has_processed" @click="handleExportCleaned">
              下载清洗后
            </el-button>
          </el-space>
        </div>
      </div>

      <div class="table-card ri-table-flat">
        <div ref="tableWrapRef" class="table-wrap">
          <el-table :data="preview?.rows || []" stripe :height="tableHeight" style="width: 100%" class="flat-table">
            <el-table-column
              v-for="col in preview?.columns || []"
              :key="col"
              :prop="col"
              :label="col"
              min-width="120"
              show-overflow-tooltip
            />
          </el-table>
        </div>
        <div class="pager">
          <el-pagination
            v-model:current-page="page"
            :page-size="preview?.page_size || 50"
            :total="preview?.total_rows || 0"
            layout="total, prev, pager, next"
            @current-change="loadPreview"
          />
        </div>
      </div>
    </template>
    <el-empty v-else-if="!loading" description="数据集不存在" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useContainerHeight } from '@/composables/useContainerHeight'
import { downloadWithAuth, exportCleanedUrl, exportOriginalUrl } from '@/api/exports'
import DatasetStepNav from '@/components/DatasetStepNav.vue'
import { getDataset, previewDataset, type DatasetDetail, type PreviewData } from '@/api/datasets'
import { useDatasetStore } from '@/stores/dataset'

const route = useRoute()
const datasetId = Number(route.params.id)
const datasetStore = useDatasetStore()

const loading = ref(false)
const detail = ref<DatasetDetail | null>(null)
const preview = ref<PreviewData | null>(null)
const page = ref(1)
const source = ref<'original' | 'processed'>('original')
const tableWrapRef = ref<HTMLElement | null>(null)
const { height: tableHeight, measure } = useContainerHeight(tableWrapRef)

watch(
  () => route.params.id,
  (id) => {
    if (id) datasetStore.setCurrentId(Number(id))
  },
  { immediate: true },
)

async function loadDetail() {
  const res = await getDataset(datasetId)
  detail.value = res.data.data
  datasetStore.setCurrentId(datasetId, detail.value.dataset_name)
}

async function loadPreview(p = 1) {
  page.value = p
  loading.value = true
  try {
    const res = await previewDataset(datasetId, p, source.value)
    preview.value = res.data.data
  } catch {
    if (source.value === 'processed') {
      source.value = 'original'
      ElMessage.warning('尚无清洗后数据，已切换为原始数据')
      await loadPreview(p)
    }
  } finally {
    loading.value = false
    measure()
  }
}

function handleExportOriginal() {
  downloadWithAuth(exportOriginalUrl(datasetId), detail.value?.file_name)
}

function handleExportCleaned() {
  downloadWithAuth(exportCleanedUrl(datasetId), `${detail.value?.dataset_name}_cleaned.csv`)
}

onMounted(async () => {
  loading.value = true
  try {
    await loadDetail()
    await loadPreview(1)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.detail-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  flex-shrink: 0;
}

.dataset-meta {
  margin: 0;
  font-size: 13px;
  color: var(--ri-text-muted);
}

.header-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
}

.table-card {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 16px;
  margin: 0;
}

.table-wrap {
  flex: 1;
  min-height: 0;
}

.pager {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
  flex-shrink: 0;
}
</style>
