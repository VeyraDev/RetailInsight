<template>
  <div class="datasets-page">
    <div v-if="datasets.length > 0" class="page-header">
      <el-button type="primary" :loading="uploading" @click="triggerUpload">
        上传新数据
      </el-button>
    </div>

    <el-upload
      ref="uploadRef"
      class="hidden-upload"
      :show-file-list="false"
      :http-request="handleUpload"
      accept=".csv,.xlsx,.xls"
    />

    <div v-loading="loading" class="list-section">
      <div v-if="!loading && datasets.length === 0" class="empty-panel ri-card">
        <el-upload
          :show-file-list="false"
          :http-request="handleUpload"
          accept=".csv,.xlsx,.xls"
          drag
          class="upload-area"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="el-upload__text">拖拽文件到此处，或 <em>点击上传</em></div>
          <template #tip>
            <div class="upload-tip">支持 CSV、Excel，最大 10MB</div>
          </template>
        </el-upload>
      </div>

      <div v-else class="dataset-list">
        <div v-for="ds in datasets" :key="ds.id" class="dataset-card">
            <div class="card-title">{{ ds.dataset_name }}</div>
            <div class="card-stats">
              <span>{{ ds.row_count }} 行</span>
              <span>{{ ds.column_count }} 列</span>
              <span>
                缺失
                <template v-if="ds.missing_count > 0">
                  <span class="ri-num-warn">{{ ds.missing_count }}</span>
                </template>
                <template v-else>0</template>
              </span>
            </div>
            <el-tag v-if="ds.has_processed" size="small" type="success">已清洗</el-tag>
            <div class="card-actions">
              <el-button type="primary" link @click="goDetail(ds.id)">预览</el-button>
              <el-button type="primary" link @click="goCleaning(ds.id)">清洗</el-button>
              <el-button type="primary" link @click="goCharts(ds.id)">图表</el-button>
              <el-button type="danger" link @click="handleDelete(ds.id)">删除</el-button>
            </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, type UploadInstance, type UploadRequestOptions } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { deleteDataset, listDatasets, uploadDataset, type DatasetSummary } from '@/api/datasets'
import { useDatasetStore } from '@/stores/dataset'

const router = useRouter()
const datasetStore = useDatasetStore()
const loading = ref(false)
const uploading = ref(false)
const datasets = ref<DatasetSummary[]>([])
const uploadRef = ref<UploadInstance>()

async function fetchList() {
  loading.value = true
  try {
    const res = await listDatasets()
    datasets.value = res.data.data
  } finally {
    loading.value = false
  }
}

async function handleUpload(options: UploadRequestOptions) {
  const file = options.file as File
  uploading.value = true
  loading.value = true
  try {
    await uploadDataset(file)
    ElMessage.success('上传成功')
    await fetchList()
  } catch {
    /* 拦截器已提示 */
  } finally {
    uploading.value = false
    loading.value = false
  }
}

function triggerUpload() {
  uploadRef.value?.$el.querySelector('input')?.click()
}

function goDetail(id: number) {
  const ds = datasets.value.find((d) => d.id === id)
  datasetStore.setCurrentId(id, ds?.dataset_name ?? null)
  router.push(`/datasets/${id}`)
}
function goCleaning(id: number) {
  const ds = datasets.value.find((d) => d.id === id)
  datasetStore.setCurrentId(id, ds?.dataset_name ?? null)
  router.push(`/cleaning/${id}`)
}
function goCharts(id: number) {
  const ds = datasets.value.find((d) => d.id === id)
  datasetStore.setCurrentId(id, ds?.dataset_name ?? null)
  router.push(`/charts/${id}`)
}

async function handleDelete(id: number) {
  await ElMessageBox.confirm('确定删除该数据集？', '提示', { type: 'warning' })
  await deleteDataset(id)
  ElMessage.success('已删除')
  await fetchList()
}

onMounted(fetchList)
</script>

<style scoped>
.page-header {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 10px;
  align-items: center;
  justify-content: flex-end;
}

.hidden-upload {
  display: none;
}

.empty-panel {
  max-width: 560px;
  margin: 0 auto;
  padding: 32px 24px;
}

.upload-area {
  width: 100%;
}

.upload-area :deep(.el-upload) {
  width: 100%;
}

.upload-area :deep(.el-upload-dragger) {
  width: 100%;
  padding: 40px 24px;
  border-radius: 12px;
}

.upload-icon {
  font-size: 48px;
  color: var(--ri-accent);
  margin-bottom: 12px;
}

.upload-tip {
  color: var(--ri-text-muted);
  font-size: 12px;
  text-align: center;
  margin-top: 8px;
}

.dataset-card {
  margin-bottom: 0;
  padding: 14px 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-bottom: 1px solid #f0f0f0;
}

.dataset-card:hover {
  background: rgba(45, 90, 61, 0.03);
}

.card-title {
  font-weight: 600;
  font-size: 16px;
  color: var(--ri-sidebar);
}

.card-stats {
  display: flex;
  gap: 12px;
  font-size: 13px;
  color: var(--ri-text);
}

.dataset-list {
  display: flex;
  flex-direction: column;
}

.list-section {
  flex: 1;
  min-height: 0;
}

.card-actions {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
</style>
