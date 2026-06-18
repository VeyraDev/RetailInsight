import { createRouter, createWebHistory } from 'vue-router'
import { TOKEN_KEY } from '@/types/api'
import MainLayout from '@/layouts/MainLayout.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/Login.vue'),
      meta: { public: true, title: '登录' },
    },
    {
      path: '/',
      component: MainLayout,
      children: [
        {
          path: '',
          name: 'Home',
          component: () => import('@/views/Home.vue'),
          meta: { title: '首页概览' },
        },
        {
          path: 'datasets',
          name: 'Datasets',
          component: () => import('@/views/Datasets.vue'),
          meta: { title: '数据集管理' },
        },
        {
          path: 'datasets/:id',
          name: 'DatasetDetail',
          component: () => import('@/views/DatasetDetail.vue'),
          meta: { title: '数据预览' },
        },
        {
          path: 'quality/:id?',
          name: 'Quality',
          component: () => import('@/views/Quality.vue'),
          meta: { title: '数据质量' },
        },
        {
          path: 'cleaning',
          redirect: '/datasets',
        },
        {
          path: 'cleaning/:id',
          name: 'Cleaning',
          component: () => import('@/views/Cleaning.vue'),
          meta: { title: '数据清洗' },
        },
        {
          path: 'statistics/:id?',
          name: 'Statistics',
          component: () => import('@/views/Statistics.vue'),
          meta: { title: '统计分析' },
        },
        {
          path: 'ml',
          redirect: '/datasets',
        },
        {
          path: 'ml/:id',
          name: 'MlAnalysis',
          component: () => import('@/views/MlAnalysis.vue'),
          meta: { title: '机器学习', module: 'ml' },
        },
        {
          path: 'charts',
          redirect: '/datasets',
        },
        {
          path: 'charts/:id',
          name: 'Charts',
          component: () => import('@/views/Charts.vue'),
          meta: { title: '可视化' },
        },
        {
          path: 'history',
          name: 'History',
          component: () => import('@/views/History.vue'),
          meta: { title: '历史记录' },
        },
        {
          path: 'export',
          name: 'Export',
          component: () => import('@/views/Export.vue'),
          meta: { title: '导出中心', module: 'export' },
        },
      ],
    },
  ],
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem(TOKEN_KEY)
  const isPublic = to.meta.public === true

  if (!token && !isPublic) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }
  if (token && to.path === '/login') {
    next({ path: '/' })
    return
  }
  next()
})

export default router
