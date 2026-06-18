<template>
  <div class="ri-empty-canvas" :class="{ clickable: !!$attrs.onAction }" @click="emit('action')">
    <el-icon class="empty-icon"><component :is="icon" /></el-icon>
    <p>{{ text }}</p>
  </div>
</template>

<script setup lang="ts">
import { VideoPlay } from '@element-plus/icons-vue'
import type { Component } from 'vue'

withDefaults(
  defineProps<{
    text?: string
    icon?: Component
  }>(),
  {
    text: '配置参数后点击运行分析',
    icon: () => VideoPlay,
  },
)

const emit = defineEmits<{ action: [] }>()
</script>
