<template>
  <div class="step-nav">
    <el-button v-if="prevTo" class="ri-btn-outline" @click="go(prevTo)">{{ prevLabel }}</el-button>
    <el-button v-if="nextTo" type="primary" :disabled="nextDisabled" @click="go(nextTo)">
      {{ nextLabel }}
    </el-button>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

const props = defineProps<{
  prevTo?: string
  prevLabel?: string
  nextTo?: string
  nextLabel?: string
  nextDisabled?: boolean
}>()

const router = useRouter()

function go(path: string) {
  router.push(path)
}
</script>

<style scoped>
.step-nav {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}
</style>
