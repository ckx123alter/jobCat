<script setup>
import { ref, computed } from 'vue'
import GreetingModal from './GreetingModal.vue'

const props = defineProps({
  analysis: { type: Object, required: true },
})

const showGreeting = ref(false)

const borderColor = computed(() => {
  if (props.analysis.match_score >= 80) return 'border-l-success-500'
  if (props.analysis.match_score >= 60) return 'border-l-warning-500'
  return 'border-l-danger-500'
})

const scoreColor = computed(() => {
  if (props.analysis.match_score >= 80) return 'text-success-500'
  if (props.analysis.match_score >= 60) return 'text-warning-500'
  return 'text-danger-500'
})

const interviewStatusLabel = computed(() => {
  if (props.analysis.interview_status === 'interviewed') return '已面试'
  if (props.analysis.interview_status === 'pending') return '待面试'
  return ''
})

const interviewStatusClass = computed(() => {
  if (props.analysis.interview_status === 'interviewed') return 'bg-success-50 text-success-500'
  if (props.analysis.interview_status === 'pending') return 'bg-brand-50 text-brand-600'
  return ''
})
</script>

<template>
  <div
    class="card bg-white rounded-xl border border-warm-200 shadow-sm cursor-pointer border-l-[3px] overflow-hidden hover:shadow-md transition-all"
    :class="borderColor"
    @click="$router.push(`/analysis/${analysis.id}`)"
  >
    <div class="py-3.5 px-[18px] flex justify-between items-center flex-wrap gap-2.5">
      <div class="flex-1 min-w-0">
        <div class="text-[11px] text-ink-400">{{ analysis.company_name || '未标注公司' }}</div>
        <div class="font-semibold text-sm truncate">{{ analysis.jd_title }}</div>
        <div class="text-[11px] text-ink-400">{{ analysis.created_at?.slice(0, 10) }}</div>
      </div>
      <div class="flex items-center gap-2 flex-shrink-0">
        <!-- 面试状态标签 -->
        <span
          v-if="interviewStatusLabel"
          class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold"
          :class="interviewStatusClass"
        >
          {{ interviewStatusLabel }}
        </span>
        <!-- 打招呼按钮 -->
        <button
          class="text-[11px] py-1 px-2.5 rounded-full border border-warm-200 text-ink-500 hover:border-brand-600 hover:text-brand-600 transition-colors bg-white cursor-pointer"
          @click.stop="showGreeting = true"
        >打招呼</button>
        <div class="text-center">
          <div class="text-xl font-bold" :class="scoreColor">{{ analysis.match_score }}</div>
          <div class="text-[10px] text-ink-400">分</div>
        </div>
      </div>
    </div>
  </div>

  <!-- 打招呼弹窗 -->
  <GreetingModal
    v-if="showGreeting"
    :resume-id="analysis.resume_id"
    :analysis="analysis"
    @close="showGreeting = false"
  />
</template>
