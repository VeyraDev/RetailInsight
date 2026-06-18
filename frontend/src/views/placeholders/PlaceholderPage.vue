<template>
  <div class="placeholder-page">
    <div class="ri-card placeholder-card">
      <el-empty :description="emptyText">
        <template #image>
          <el-icon :size="64" color="#2D5A3D"><Tools /></el-icon>
        </template>
      </el-empty>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Tools } from '@element-plus/icons-vue'

const route = useRoute()

const moduleMeta: Record<string, { title: string; desc: string }> = {
  datasets: { title: '数据集管理', desc: '上传、预览与管理 CSV / Excel 数据文件。' },
  quality: { title: '数据质量检测', desc: '检测缺失值、异常值与重复记录，生成质量报告。' },
  cleaning: { title: '数据清洗', desc: '配置清洗规则流水线，对比清洗前后数据质量。' },
  statistics: { title: '统计分析', desc: '描述性统计、分组聚合与相关性分析。' },
  ml: { title: '机器学习分析', desc: '聚类分群、亏损识别与销售预测。' },
  charts: { title: '可视化配置', desc: '自定义图表类型、字段与聚合参数。' },
  history: { title: '历史记录', desc: '检索清洗任务、分析任务与操作日志。' },
  export: { title: '导出中心', desc: '导出清洗数据、分析结果与 HTML 报告。' },
}

const module = computed(() => (route.meta.module as string) || 'datasets')
const title = computed(() => moduleMeta[module.value]?.title || (route.meta.title as string))
const description = computed(() => moduleMeta[module.value]?.desc || '')
const emptyText = '功能开发中，将在后续阶段开放'
</script>

<style scoped>
.placeholder-card {
  min-height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
