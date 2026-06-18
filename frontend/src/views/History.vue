<template>
  <div v-loading="loading" class="history-page ri-table-flat">
    <div class="table-toolbar">
      <el-select v-model="actionType" clearable placeholder="操作类型" style="width: 140px">
        <el-option label="上传" value="upload" />
        <el-option label="清洗" value="clean" />
        <el-option label="机器学习" value="ml" />
        <el-option label="导出" value="export" />
        <el-option label="删除" value="delete" />
        <el-option label="回滚" value="rollback" />
      </el-select>
      <el-button type="primary" @click="load">筛选</el-button>
      <el-button class="ri-btn-outline" @click="reset">重置</el-button>
    </div>

    <el-table :data="logs" size="small" class="flat-table">
      <el-table-column label="时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="类型" width="100">
        <template #default="{ row }">{{ actionLabel(row.action_type) }}</template>
      </el-table-column>
      <el-table-column prop="description" label="说明" min-width="240" show-overflow-tooltip />
      <el-table-column label="对象" width="120">
        <template #default="{ row }">{{ row.target_type }} #{{ row.target_id }}</template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { listLogs, type OperationLog } from '@/api/logs'

const loading = ref(false)
const actionType = ref('')
const logs = ref<OperationLog[]>([])

const actionMap: Record<string, string> = {
  upload: '上传',
  clean: '清洗',
  ml: '机器学习',
  export: '导出',
  delete: '删除',
  rollback: '回滚',
}

function actionLabel(t: string) {
  return actionMap[t] || t
}

function formatTime(iso: string) {
  return new Date(iso).toLocaleString('zh-CN', { hour12: false })
}

async function load() {
  loading.value = true
  try {
    const res = await listLogs(actionType.value ? { action_type: actionType.value } : {})
    logs.value = res.data.data
  } finally {
    loading.value = false
  }
}

function reset() {
  actionType.value = ''
  load()
}

onMounted(load)
</script>

<style scoped>
.history-page {
  height: 100%;
  overflow: hidden;
}

.flat-table {
  flex: 1;
  min-height: 0;
}
</style>
