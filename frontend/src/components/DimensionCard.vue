<script setup>
import ScoreBar from './ScoreBar.vue'

defineProps({
  name: { type: String, default: '' },
  score: { type: Number, default: 0 },
  weight: { type: String, default: '-' },
  showTip: { type: Boolean, default: false },
})
</script>

<template>
  <div class="bg-[#FAFAFA] rounded-lg p-2.5 border border-warm-100 transition-all hover:border-brand-600 hover:shadow-sm cursor-pointer">
    <div class="flex justify-between items-center mb-1">
      <span class="text-[11px] font-semibold text-ink-600">{{ name }}</span>
      <span
        class="text-xs font-bold"
        :class="{
          'text-success-500': score >= 80,
          'text-warning-500': score >= 60,
          'text-danger-500': score < 60,
        }"
      >
        {{ score }}
      </span>
    </div>
    <ScoreBar :score="score" />
    <div class="text-[10px] text-ink-400 mt-0.5">权重 {{ weight }}</div>
  </div>
</template>
