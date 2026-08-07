<script setup>
defineProps({
  suggestion: { type: Object, required: true },
})

const priorityClass = {
  '高': 'border-l-danger-500 bg-danger-50',
  '中': 'border-l-warning-500 bg-warning-50',
  '低': 'border-l-brand-600 bg-brand-50',
}
</script>

<template>
  <div
    class="border-l-[3px] p-3 rounded-r-lg mb-2.5"
    :class="priorityClass[suggestion.priority] || priorityClass['低']"
  >
    <div class="flex justify-between items-center mb-1.5">
      <span class="font-bold text-sm">{{ suggestion.section }}</span>
      <span
        class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold"
        :class="{
          'bg-warning-500 text-white': suggestion.priority === '高',
          'bg-brand-600 text-white': suggestion.priority === '中',
          'bg-ink-400 text-white': suggestion.priority === '低',
        }"
      >
        {{ suggestion.priority }}优先级
      </span>
    </div>
    <div v-if="suggestion.original" class="text-xs text-ink-400 mb-1">原文：{{ suggestion.original }}</div>
    <div class="text-[13px]">{{ suggestion.rewritten || suggestion.suggestion }}</div>
    <div class="text-[11px] text-ink-400 mt-1">{{ suggestion.reason }}</div>
  </div>
</template>
