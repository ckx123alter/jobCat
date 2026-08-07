<script setup>
defineProps({
  type: { type: String, default: 'interviewer' }, // interviewer | user | system
  text: { type: String, default: '' },
  category: { type: String, default: '' },
})

const bubbleClass = {
  interviewer: 'bg-[#FAFAFA] border border-warm-200 rounded-bl-md',
  user: 'bg-brand-50 border border-brand-200/20 rounded-br-md',
}
</script>

<template>
  <div v-if="type === 'system'" class="text-center py-2 text-xs text-ink-400">
    {{ text }}
  </div>
  <div v-else class="mb-3 animate-[fadeIn_0.3s_ease]" :class="{ 'text-right': type === 'user' }">
    <div
      class="inline-block max-w-[80%] px-4 py-3 rounded-2xl text-[13px] leading-relaxed"
      :class="bubbleClass[type] || bubbleClass.interviewer"
    >
      <strong v-if="type === 'interviewer'" class="text-ink-900">[面试官]</strong>
      <strong v-else class="text-brand-600">[你]</strong>
      <span v-if="category" class="inline-block ml-2 px-2 py-0.5 rounded-xl text-[10px] font-semibold bg-brand-50 text-brand-600">{{ category }}</span>
      <br v-if="type === 'interviewer' && category" />
      <span v-else> </span>
      {{ text }}
    </div>
  </div>
</template>
