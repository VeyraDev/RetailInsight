import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getColumns, listDatasets, type ColumnInfo } from '@/api/datasets'

const STORAGE_KEY = 'ri_current_dataset_id'

function readStoredId(): number | null {
  const raw = localStorage.getItem(STORAGE_KEY)
  if (!raw) return null
  const id = Number(raw)
  return Number.isFinite(id) && id > 0 ? id : null
}

export const useDatasetStore = defineStore('dataset', () => {
  const currentId = ref<number | null>(readStoredId())
  const currentName = ref<string | null>(null)
  const columns = ref<ColumnInfo[]>([])

  function setCurrentId(id: number | null, name?: string | null) {
    currentId.value = id
    if (name !== undefined) {
      currentName.value = name
    }
    if (id != null && id > 0) {
      localStorage.setItem(STORAGE_KEY, String(id))
    } else {
      localStorage.removeItem(STORAGE_KEY)
      currentName.value = null
    }
  }

  async function resolveCurrentId(): Promise<number | null> {
    if (currentId.value) return currentId.value
    const stored = readStoredId()
    if (stored) {
      currentId.value = stored
      return stored
    }
    try {
      const res = await listDatasets()
      const first = res.data.data[0]
      if (first) {
        setCurrentId(first.id)
        return first.id
      }
    } catch {
      /* 未登录等由拦截器处理 */
    }
    return null
  }

  async function loadColumns(datasetId: number) {
    currentId.value = datasetId
    localStorage.setItem(STORAGE_KEY, String(datasetId))
    const res = await getColumns(datasetId)
    columns.value = res.data.data
    return columns.value
  }

  function clear() {
    currentId.value = null
    currentName.value = null
    columns.value = []
    localStorage.removeItem(STORAGE_KEY)
  }

  return { currentId, currentName, columns, setCurrentId, resolveCurrentId, loadColumns, clear }
})
