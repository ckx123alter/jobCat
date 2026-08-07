<script setup>
import { ref, onMounted, inject } from 'vue'

const toast = inject('toast')
const analyses = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    analyses.value = await fetch('/api/interviews').then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
  } catch (e) {
    toast?.('加载失败', 'error')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="max-w-4xl mx-auto px-5 py-7">
    <div class="flex justify-between items-center mb-6 flex-wrap gap-3">
      <h2 class="text-[22px] font-bold text-ink-900">模拟面试</h2>
    </div>

    <div v-if="loading" class="text-center py-12">
      <div class="w-6 h-6 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-3"></div>
      <div class="text-sm text-ink-400">加载中...</div>
    </div>

    <div v-else-if="!analyses.length" class="text-center py-12 text-ink-400">
      <h3 class="text-base text-ink-600 mb-2">还没有面试记录</h3>
      <p class="text-[13px] mb-1">完成JD分析后，岗位会自动出现在这里</p>
      <p class="text-xs text-ink-400">流程：JD分析 → 自动加入面试列表 → 开始模拟面试</p>
    </div>

    <div v-else class="flex flex-col gap-2">
      <div
        v-for="a in analyses"
        :key="a.id"
        class="bg-white rounded-xl border border-warm-200 shadow-sm border-l-[3px] overflow-hidden hover:shadow-md transition-all cursor-pointer"
        :class="{
          'border-l-success-500': a.interview_status === 'interviewed',
          'border-l-warning-500': a.interview_status === 'pending',
        }"
        @click="a.interview_status === 'interviewed' ? $router.push(`/resume/${a.resume_id}/interview?analysis_id=${a.id}&view=report`) : $router.push(`/resume/${a.resume_id}/interview?analysis_id=${a.id}`)"
      >
        <div class="py-3.5 px-[18px] flex justify-between items-center flex-wrap gap-2.5">
          <div class="flex-1 min-w-0">
            <div class="text-[11px] text-ink-400">{{ a.company_name || '未标注公司' }}</div>
            <div class="font-semibold text-sm truncate">{{ a.jd_title }}</div>
            <div class="text-[11px] text-ink-400">{{ a.created_at?.slice(0, 10) }}</div>
          </div>
          <div class="flex items-center gap-3 flex-shrink-0">
            <!-- 面试状态 -->
            <span
              v-if="a.interview_status === 'interviewed'"
              class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold bg-success-50 text-success-500"
            >已面试</span>
            <span
              v-else-if="a.interview_status === 'pending'"
              class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold bg-brand-50 text-brand-600"
            >待面试</span>

            <!-- 开始面试按钮（始终显示，待面试和已面试都可用） -->
            <router-link
              :to="`/resume/${a.resume_id}/interview?analysis_id=${a.id}`"
              class="inline-flex text-xs py-1.5 px-3 rounded-full border border-warm-200 text-ink-600 no-underline hover:border-brand-600 hover:text-brand-600 transition-colors"
              @click.stop
            >
              开始面试
            </router-link>

            <!-- 面试分数（仅已面试显示） -->
            <div v-if="a.interview_status === 'interviewed'" class="text-center">
              <div
                class="text-xl font-bold"
                :class="{
                  'text-success-500': a.interview_score >= 80,
                  'text-warning-500': a.interview_score >= 60,
                  'text-danger-500': a.interview_score < 60,
                }"
              >{{ a.interview_score }}</div>
              <div class="text-[10px] text-ink-400">分</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
