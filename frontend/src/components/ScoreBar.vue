<script setup>
import { computed } from 'vue'

const props = defineProps({
  score: { type: Number, default: 0 },
})

const color = computed(() => {
  if (props.score >= 80) return 'bg-success-500'
  if (props.score >= 60) return 'bg-warning-500'
  return 'bg-danger-500'
})
</script>

<template>
  <div class="h-1.5 bg-warm-200 rounded-full overflow-hidden">
    <div
      class="h-full rounded-full transition-all duration-800 ease-out"
      :class="color"
      :style="{ width: score + '%' }"
    ></div>
  </div>
</template>
