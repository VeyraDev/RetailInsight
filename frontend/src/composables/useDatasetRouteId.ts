import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getDataset } from '@/api/datasets'
import { useDatasetStore } from '@/stores/dataset'

/** 从路由解析有效 datasetId，无效时回退 store / 数据集列表 */
export function useDatasetRouteId() {
  const route = useRoute()
  const router = useRouter()
  const datasetStore = useDatasetStore()
  const datasetId = ref(0)
  const hasProcessed = ref(false)
  const ready = ref(false)

  onMounted(async () => {
    let id = Number(route.params.id)
    if (!Number.isFinite(id) || id <= 0) {
      const resolved = await datasetStore.resolveCurrentId()
      if (!resolved) {
        ElMessage.warning('请先上传并选择数据集')
        router.replace('/datasets')
        return
      }
      if (route.name) {
        await router.replace({ name: route.name, params: { ...route.params, id: String(resolved) } })
      }
      id = resolved
    }
    try {
      const ds = await getDataset(id)
      hasProcessed.value = ds.data.data.has_processed
      datasetId.value = id
      datasetStore.setCurrentId(id)
      ready.value = true
    } catch {
      datasetStore.clear()
      ElMessage.warning('数据集不存在或已删除，请重新选择')
      router.replace('/datasets')
    }
  })

  return { datasetId, hasProcessed, ready }
}
