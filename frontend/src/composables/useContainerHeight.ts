import { onMounted, onUnmounted, ref, type Ref } from 'vue'

/** 根据容器剩余高度给 el-table 赋值 */
export function useContainerHeight(containerRef: Ref<HTMLElement | null>, extraOffset = 0) {
  const height = ref(320)

  function measure() {
    if (!containerRef.value) return
    height.value = Math.max(200, containerRef.value.clientHeight - extraOffset)
  }

  let ro: ResizeObserver | null = null

  onMounted(() => {
    measure()
    ro = new ResizeObserver(measure)
    if (containerRef.value) ro.observe(containerRef.value)
    window.addEventListener('resize', measure)
  })

  onUnmounted(() => {
    ro?.disconnect()
    window.removeEventListener('resize', measure)
  })

  return { height, measure }
}
