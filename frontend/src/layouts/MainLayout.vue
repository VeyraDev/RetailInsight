<template>
  <el-container class="main-layout">
    <el-aside :width="collapsed ? '64px' : '220px'" class="sidebar">
      <div class="logo" :class="{ 'logo-collapsed': collapsed }">
        <span class="logo-icon">R</span>
        <span v-show="!collapsed" class="logo-text">RetailInsight</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="collapsed"
        :collapse-transition="false"
        background-color="#2D5A3D"
        text-color="#E8EFE9"
        active-text-color="#F5D4A8"
        @select="onMenuSelect"
      >
        <el-menu-item v-for="item in menuItems" :key="item.path" :index="menuIndex(item)">
          <el-icon><component :is="item.icon" /></el-icon>
          <template #title>{{ item.title }}</template>
        </el-menu-item>
      </el-menu>
      <button type="button" class="sidebar-toggle" :title="collapsed ? '展开侧栏' : '收起侧栏'" @click="collapsed = !collapsed">
        <el-icon><Fold v-if="!collapsed" /><Expand v-else /></el-icon>
        <span v-show="!collapsed">收起侧栏</span>
      </button>
    </el-aside>

    <el-container class="main-container">
      <el-header class="header">
        <div class="header-left">
          <el-breadcrumb separator="/" class="nav-breadcrumb">
            <el-breadcrumb-item v-for="(crumb, index) in breadcrumbs" :key="index">
              <router-link v-if="crumb.to" :to="crumb.to" class="crumb-link">{{ crumb.label }}</router-link>
              <span v-else class="crumb-current">{{ crumb.label }}</span>
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-icon><User /></el-icon>
          <span class="username">{{ userStore.user?.username || '用户' }}</span>
          <el-button type="primary" link @click="handleLogout">退出</el-button>
        </div>
      </el-header>
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useDatasetStore } from '@/stores/dataset'
import { useUserStore } from '@/stores/user'
import { activeMenuIndex, resolveWorkflowPath } from '@/utils/navigation'
import {
  HomeFilled,
  FolderOpened,
  Warning,
  Brush,
  DataAnalysis,
  Cpu,
  PieChart,
  Clock,
  Download,
  Fold,
  Expand,
  User,
} from '@element-plus/icons-vue'

interface BreadcrumbItem {
  label: string
  to?: string
}

interface MenuItem {
  path: string
  title: string
  icon: typeof HomeFilled
  workflow?: boolean
}

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const datasetStore = useDatasetStore()
const collapsed = ref(false)

const menuItems: MenuItem[] = [
  { path: '/', title: '首页概览', icon: HomeFilled },
  { path: '/datasets', title: '数据集管理', icon: FolderOpened },
  { path: '/quality', title: '数据质量', icon: Warning, workflow: true },
  { path: '/cleaning', title: '数据清洗', icon: Brush, workflow: true },
  { path: '/statistics', title: '统计分析', icon: DataAnalysis, workflow: true },
  { path: '/ml', title: '机器学习', icon: Cpu, workflow: true },
  { path: '/charts', title: '可视化', icon: PieChart, workflow: true },
  { path: '/history', title: '历史记录', icon: Clock },
  { path: '/export', title: '导出中心', icon: Download },
]

const workflowId = computed(() => {
  const fromRoute = route.params.id as string | undefined
  if (fromRoute) return fromRoute
  if (datasetStore.currentId) return String(datasetStore.currentId)
  return null
})

watch(
  () => route.params.id,
  (id) => {
    if (id) datasetStore.setCurrentId(Number(id))
  },
  { immediate: true },
)

const activeMenu = computed(() => activeMenuIndex(route.name, route.path, workflowId.value))

function menuIndex(item: MenuItem): string {
  return item.path
}

async function onMenuSelect(index: string) {
  const item = menuItems.find((m) => m.path === index)
  if (!item) {
    router.push(index)
    return
  }
  if (item.workflow) {
    let id = workflowId.value
    if (!id) {
      const resolved = await datasetStore.resolveCurrentId()
      id = resolved ? String(resolved) : null
    }
    if (!id) {
      ElMessage.warning('请先在「数据集管理」中上传数据集')
      router.push('/datasets')
      return
    }
    datasetStore.setCurrentId(Number(id))
    router.push(resolveWorkflowPath(item.path, id))
    return
  }
  router.push(index)
}

const breadcrumbs = computed((): BreadcrumbItem[] => {
  const id = workflowId.value
  const title = (route.meta.title as string) || '首页'

  if (route.name === 'DatasetDetail' && id) {
    const name = datasetStore.currentName || '数据预览'
    return [
      { label: '数据集管理', to: '/datasets' },
      { label: name },
    ]
  }
  if (route.name === 'Quality' && id) {
    return [
      { label: '数据集管理', to: '/datasets' },
      { label: '数据预览', to: `/datasets/${id}` },
      { label: '数据质量' },
    ]
  }
  if (route.name === 'Cleaning' && id) {
    return [
      { label: '数据集管理', to: '/datasets' },
      { label: '数据预览', to: `/datasets/${id}` },
      { label: '数据清洗' },
    ]
  }
  if (route.name === 'Statistics' && id) {
    return [
      { label: '数据集管理', to: '/datasets' },
      { label: '数据清洗', to: `/cleaning/${id}` },
      { label: '统计分析' },
    ]
  }
  if (route.name === 'MlAnalysis' && id) {
    return [
      { label: '数据集管理', to: '/datasets' },
      { label: '统计分析', to: `/statistics/${id}` },
      { label: '机器学习' },
    ]
  }
  if (route.name === 'Charts' && id) {
    return [
      { label: '数据集管理', to: '/datasets' },
      { label: '机器学习', to: `/ml/${id}` },
      { label: '可视化' },
    ]
  }
  if (route.path.startsWith('/datasets') && route.name === 'Datasets') {
    return [{ label: '数据集管理' }]
  }
  return [{ label: title }]
})

function handleLogout() {
  userStore.logout()
  datasetStore.clear()
  router.push('/login')
}
</script>

<style scoped>
.main-layout {
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  background: var(--ri-sidebar);
  transition: width 0.2s ease;
  overflow: hidden;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
}

.sidebar :deep(.el-menu) {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  border-right: none;
}

.sidebar-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  padding: 12px 8px;
  border: none;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
  background: transparent;
  color: #e8efe9;
  font-size: 13px;
  cursor: pointer;
  flex-shrink: 0;
}

.sidebar-toggle:hover {
  background: rgba(255, 255, 255, 0.08);
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 16px;
  color: #f7f5f0;
  flex-shrink: 0;
}

.logo-collapsed {
  justify-content: center;
  padding: 20px 8px;
}

.logo-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: var(--ri-accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 18px;
}

.logo-text {
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
}

.main-container {
  background: var(--ri-bg);
  min-width: 0;
  overflow: hidden;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--ri-card-bg);
  border-bottom: 1px solid var(--ri-border);
  height: 56px;
  padding: 0 20px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  min-width: 0;
}

.nav-breadcrumb {
  display: flex;
  align-items: center;
  line-height: 1.2;
}

.nav-breadcrumb :deep(.el-breadcrumb__inner) {
  font-weight: inherit;
}

.nav-breadcrumb :deep(.el-breadcrumb__separator) {
  color: #a8a8a8;
  font-weight: 400;
}

.crumb-link {
  color: var(--ri-text-muted);
  text-decoration: none;
  font-size: 15px;
  font-weight: 400;
}

.crumb-link:hover {
  color: var(--ri-sidebar);
}

.crumb-current {
  color: var(--ri-sidebar);
  font-weight: 700;
  font-size: 17px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--ri-text-muted);
  font-size: 14px;
  flex-shrink: 0;
}

.username {
  color: var(--ri-text);
}

.main-content {
  padding: 8px 20px 16px;
  overflow: hidden;
  height: calc(100vh - 56px);
}
</style>
