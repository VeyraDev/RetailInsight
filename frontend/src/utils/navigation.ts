/** 需要数据集 ID 才能进入的业务模块 */
export const WORKFLOW_PREFIXES = ['/cleaning', '/charts', '/quality', '/statistics', '/ml'] as const

export function isWorkflowPath(path: string): boolean {
  return WORKFLOW_PREFIXES.some((p) => path === p || path.startsWith(`${p}/`))
}

export function resolveWorkflowPath(basePath: string, datasetId?: string | number | null): string {
  if (!WORKFLOW_PREFIXES.includes(basePath as (typeof WORKFLOW_PREFIXES)[number])) {
    return basePath
  }
  if (datasetId) return `${basePath}/${datasetId}`
  return basePath
}

/** 侧栏菜单高亮：用稳定 path，避免与动态 id 路径不一致 */
export function sidebarActivePath(routeName: string | symbol | null | undefined): string {
  const map: Record<string, string> = {
    Home: '/',
    Datasets: '/datasets',
    DatasetDetail: '/datasets',
    Quality: '/quality',
    Cleaning: '/cleaning',
    Statistics: '/statistics',
    MlAnalysis: '/ml',
    Charts: '/charts',
    History: '/history',
    Export: '/export',
  }
  return map[String(routeName || '')] || '/'
}

export function activeMenuIndex(routeName: string | symbol | null | undefined, fullPath: string, datasetId?: string | null): string {
  const resolved = sidebarActivePath(routeName)
  if (resolved !== '/') return resolved
  return fullPath
}
