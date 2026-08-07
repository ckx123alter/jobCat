<script setup>
import { ref, onMounted, inject, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ScoreCircle from '../components/ScoreCircle.vue'
import DimensionCard from '../components/DimensionCard.vue'
import SuggestionCard from '../components/SuggestionCard.vue'

const route = useRoute()
const router = useRouter()
const toast = inject('toast')
const analysisId = Number(route.params.id)

const analysis = ref(null)
const loading = ref(true)

const interviewStatusLabel = computed(() => {
  if (analysis.value?.interview_status === 'interviewed') return '已面试'
  if (analysis.value?.interview_status === 'pending') return '待面试'
  return ''
})

onMounted(async () => {
  try {
    analysis.value = await fetch(`/api/jd/analysis/${analysisId}`).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
  } catch (e) {
    toast?.('加载失败', 'error')
  } finally {
    loading.value = false
  }
})

function goToInterview() {
  if (analysis.value) {
    router.push(`/resume/${analysis.value.resume_id}/interview?analysis_id=${analysis.value.id}`)
  }
}
</script>

<template>
  <div class="max-w-4xl mx-auto px-5 py-7">
    <div class="flex items-center gap-3 mb-6">
      <button class="btn-outline text-xs py-1.5 px-3 rounded-full border border-warm-200 text-ink-600 cursor-pointer" @click="$router.back()">← 返回</button>
      <h2 class="text-[22px] font-bold text-ink-900">分析结果</h2>
    </div>

    <div v-if="loading" class="text-center py-12">
      <div class="w-6 h-6 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-3"></div>
      <div class="text-sm text-ink-400">加载中...</div>
    </div>

    <template v-else-if="analysis">
      <!-- 操作栏 -->
      <div class="flex justify-between items-center mb-5 flex-wrap gap-2">
        <div class="flex items-center gap-2">
          <span
            v-if="interviewStatusLabel"
            class="inline-block px-3 py-1 rounded-xl text-[12px] font-semibold"
            :class="analysis.interview_status === 'interviewed' ? 'bg-success-50 text-success-500' : 'bg-brand-50 text-brand-600'"
          >
            {{ interviewStatusLabel }}
          </span>
        </div>
        <div class="flex gap-2">
          <router-link
            v-if="analysis.interview_status !== 'interviewed'"
            :to="`/resume/${analysis.resume_id}/interview?analysis_id=${analysis.id}`"
            class="btn-primary inline-flex text-sm py-2 px-5 rounded-full font-semibold no-underline"
          >
            开始模拟面试 →
          </router-link>
        </div>
      </div>

      <!-- 总分数 + JD 要求 -->
      <div class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5 p-5">
        <div class="flex items-start gap-8 flex-wrap">
          <ScoreCircle :score="analysis.match_score" />
          <div class="flex-1 min-w-[300px] text-left">
            <div class="flex items-center gap-3 mb-2">
              <span v-if="analysis.company_name" class="text-sm font-semibold text-ink-900">{{ analysis.company_name }}</span>
              <span class="text-sm text-ink-600">{{ analysis.jd_title }}</span>
              <span class="text-[11px] text-ink-400">分析时间：{{ analysis.created_at?.slice(0, 16) }}</span>
            </div>
            <pre class="text-[13px] text-ink-700 leading-relaxed whitespace-pre-wrap bg-warm-50 rounded-lg p-4 max-h-[360px] overflow-y-auto">{{ analysis.jd_content || '未填写' }}</pre>
          </div>
        </div>

        <!-- 六维度 -->
        <div v-if="analysis.analysis?.score_breakdown" class="grid grid-cols-3 gap-2.5 mt-5 text-left">
          <DimensionCard
            v-for="(dim, name) in analysis.analysis.score_breakdown"
            :key="name"
            :name="name"
            :score="typeof dim === 'object' ? dim.score : dim"
            :weight="typeof dim === 'object' ? (dim.weight || '-') : '-'"
          />
        </div>
      </div>

      <!-- 优势与不足 -->
      <div class="flex gap-4 mb-5 flex-wrap">
        <div class="flex-1 min-w-[220px] bg-white rounded-xl border border-warm-200 shadow-sm">
          <div class="text-sm font-semibold text-success-500 px-5 py-3.5 border-b border-warm-100">优势</div>
          <div class="p-5">
            <div v-for="(s, i) in (analysis.analysis?.strengths || [])" :key="i" class="py-1.5 border-b border-warm-100 text-[13px] last:border-0">{{ s }}</div>
            <div v-if="!analysis.analysis?.strengths?.length" class="text-sm text-ink-400">暂无</div>
          </div>
        </div>
        <div class="flex-1 min-w-[220px] bg-white rounded-xl border border-warm-200 shadow-sm">
          <div class="text-sm font-semibold text-danger-500 px-5 py-3.5 border-b border-warm-100">不足</div>
          <div class="p-5">
            <div v-for="(w, i) in (analysis.analysis?.weaknesses || [])" :key="i" class="py-1.5 border-b border-warm-100 text-[13px] last:border-0">{{ w }}</div>
            <div v-if="!analysis.analysis?.weaknesses?.length" class="text-sm text-ink-400">暂无</div>
          </div>
        </div>
      </div>

      <!-- 关键差距 -->
      <div v-if="analysis.analysis?.critical_gaps" class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5">
        <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">关键差距分析</div>
        <div class="p-5 flex gap-4 flex-wrap">
          <div v-if="analysis.analysis.critical_gaps.must_have_missing?.length" class="flex-1 min-w-[220px]">
            <div class="font-bold text-danger-500 mb-2">JD 要求但简历缺失</div>
            <div v-for="(item, i) in analysis.analysis.critical_gaps.must_have_missing" :key="i" class="py-1.5 px-2.5 bg-danger-50/50 rounded-md mb-1 text-[13px]">{{ item }}</div>
          </div>
          <div v-if="analysis.analysis.critical_gaps.nice_to_have_extra?.length" class="flex-1 min-w-[220px]">
            <div class="font-bold text-success-500 mb-2">简历亮点（JD未要求但加分）</div>
            <div v-for="(item, i) in analysis.analysis.critical_gaps.nice_to_have_extra" :key="i" class="py-1.5 px-2.5 bg-success-50/50 rounded-md mb-1 text-[13px]">{{ item }}</div>
          </div>
        </div>
      </div>

      <!-- 简历修改建议 -->
      <div v-if="analysis.analysis?.resume_suggestions?.length" class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5">
        <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">简历修改建议</div>
        <div class="p-5">
          <SuggestionCard v-for="(s, i) in analysis.analysis.resume_suggestions" :key="i" :suggestion="s" />
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.btn-primary { background: var(--color-brand-600); color: #fff; transition: all 0.2s; cursor: pointer; border: none; }
.btn-primary:hover { background: #6A3E1E; }
.btn-outline { background: transparent; border: 1.5px solid var(--color-warm-200); color: var(--color-ink-600); border-radius: 9999px; cursor: pointer; transition: all 0.2s; }
.btn-outline:hover { border-color: var(--color-brand-600); color: var(--color-brand-600); }
</style>
