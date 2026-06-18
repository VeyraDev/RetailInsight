<template>
  <div class="home-page">
    <div v-loading="loading" class="ri-metrics-bar">
      <div v-for="item in stats" :key="item.label" class="ri-metric-item">
        <div class="ri-metric-value">{{ item.value }}</div>
        <div class="ri-metric-label">{{ item.label }}</div>
      </div>
    </div>

    <section class="home-section">
      <h3 class="section-label">最近数据集</h3>
      <el-empty v-if="!recent.length" description="暂无数据集">
        <el-button type="primary" @click="$router.push('/datasets')">去上传</el-button>
      </el-empty>
      <el-table v-else :data="recent" size="small" class="flat-table">
        <el-table-column prop="dataset_name" label="名称" />
        <el-table-column prop="row_count" label="行数" width="80" />
        <el-table-column label="缺失" width="80">
          <template #default="{ row }">
            <span v-if="row.missing_count > 0" class="ri-num-warn">{{ row.missing_count }}</span>
            <span v-else>0</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button type="primary" link @click="$router.push(`/datasets/${row.id}`)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { listDatasets, type DatasetSummary } from '@/api/datasets'
import { listCharts } from '@/api/charts'
import { listMlTasks } from '@/api/ml'

const loading = ref(false)
const datasets = ref<DatasetSummary[]>([])
const mlCount = ref(0)
const chartCount = ref(0)

const recent = computed(() => datasets.value.slice(0, 5))

const avgQuality = computed(() => {
  const scored = datasets.value.filter((d) => d.quality_score != null)
  if (!scored.length) return '—'
  const avg = scored.reduce((s, d) => s + (d.quality_score ?? 0), 0) / scored.length
  return avg.toFixed(1)
})

const stats = computed(() => [
  { label: '数据集', value: datasets.value.length },
  { label: '平均质量分', value: avgQuality.value },
  { label: '分析任务', value: mlCount.value },
  { label: '已保存图表', value: chartCount.value },
])

onMounted(async () => {
  loading.value = true
  try {
    const [dsRes, mlRes, chartRes] = await Promise.all([
      listDatasets(),
      listMlTasks(),
      listCharts(),
    ])
    datasets.value = dsRes.data.data
    mlCount.value = mlRes.data.data.length
    chartCount.value = chartRes.data.data.length
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.home-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: auto;
}

.home-page .ri-metrics-bar {
  margin: -8px -20px 20px;
  padding: 16px 8px;
  border-bottom: 1px solid var(--ri-divider);
}

.home-section {
  flex: 1;
  min-height: 0;
}

.section-label {
  margin: 0 0 12px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ri-sidebar);
}

.flat-table :deep(.el-table__inner-wrapper::before) {
  display: none;
}

.flat-table :deep(td.el-table__cell) {
  border-bottom: 1px solid #f0f0f0;
}
</style>
