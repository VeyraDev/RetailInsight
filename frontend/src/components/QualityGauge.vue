<template>
  <div class="quality-gauge" :title="`质量评分 ${displayScore}`">
    <svg viewBox="0 0 42 42" class="gauge-svg">
      <circle class="gauge-track" cx="21" cy="21" r="15.9155" />
      <circle
        class="gauge-fill"
        :class="level"
        cx="21"
        cy="21"
        r="15.9155"
        :stroke-dasharray="`${pct} ${100 - pct}`"
      />
    </svg>
    <span class="gauge-value">{{ displayScore }}</span>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ score: number }>()

const pct = computed(() => Math.min(100, Math.max(0, props.score)))
const displayScore = computed(() => props.score.toFixed(1))
const level = computed(() => {
  if (props.score >= 80) return 'good'
  if (props.score >= 60) return 'mid'
  return 'low'
})
</script>

<style scoped>
.quality-gauge {
  position: relative;
  width: 52px;
  height: 52px;
  flex-shrink: 0;
}

.gauge-svg {
  width: 100%;
  height: 100%;
  transform: rotate(-90deg);
}

.gauge-track {
  fill: none;
  stroke: #e8ece9;
  stroke-width: 3;
}

.gauge-fill {
  fill: none;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-dashoffset: 0;
}

.gauge-fill.good { stroke: #2d5a3d; }
.gauge-fill.mid { stroke: #c17a3a; }
.gauge-fill.low { stroke: #c45656; }

.gauge-value {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: var(--ri-sidebar);
}
</style>
