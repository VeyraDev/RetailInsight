<template>
  <div v-if="loading" class="ri-async-state">
    <el-icon class="spin"><Loading /></el-icon>
    <p>{{ loadingText }}</p>
  </div>
  <div v-else-if="error" class="ri-async-state">
    <p class="error-text">{{ error }}</p>
    <el-button v-if="retry" class="ri-btn-outline" size="small" @click="retry">重试</el-button>
  </div>
  <div v-else-if="empty" class="ri-async-state">
    <p>{{ emptyText }}</p>
    <slot name="empty-action" />
  </div>
  <slot v-else />
</template>

<script setup lang="ts">
import { Loading } from '@element-plus/icons-vue'

withDefaults(
  defineProps<{
    loading?: boolean
    error?: string
    empty?: boolean
    loadingText?: string
    emptyText?: string
    retry?: () => void
  }>(),
  {
    loading: false,
    empty: false,
    loadingText: '加载中…',
    emptyText: '暂无数据',
  },
)
</script>

<style scoped>
.ri-async-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 32px;
  color: var(--ri-text-muted);
  font-size: 13px;
}

.spin {
  font-size: 28px;
  animation: spin 1s linear infinite;
  color: var(--ri-sidebar);
}

.error-text {
  color: var(--ri-warn);
  margin: 0;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
