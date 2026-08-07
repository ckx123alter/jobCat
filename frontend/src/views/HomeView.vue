<script setup>
import { ref, onMounted, inject } from 'vue'
import ResumeCard from '../components/ResumeCard.vue'
import AnalysisCard from '../components/AnalysisCard.vue'

const toast = inject('toast')
const resumes = ref([])
const analyses = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const r = await fetch('/api/resumes').then(res => { if (!res.ok) throw new Error(`HTTP ${res.status}`); return res.json() })
    resumes.value = Array.isArray(r) ? r : []
    const allAnalyses = []
    for (const resume of resumes.value) {
      try {
        const hist = await fetch(`/api/jd/history/${resume.id}`).then(res => { if (!res.ok) throw new Error(`HTTP ${res.status}`); return res.json() })
        allAnalyses.push(...(Array.isArray(hist) ? hist : []))
      } catch { /* skip failed history loads */ }
    }
    analyses.value = allAnalyses.sort((a, b) => new Date(b.created_at) - new Date(a.created_at)).slice(0, 10)
  } catch (e) {
    toast?.('加载失败：' + e.message, 'error')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="max-w-5xl mx-auto px-5 py-7">
    <!-- 加载 / 空状态 -->
    <div v-if="loading" class="text-center py-12">
      <div class="w-6 h-6 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-3"></div>
      <div class="text-sm text-ink-400">加载中...</div>
    </div>

    <div v-else-if="!resumes.length" class="text-center py-12 text-ink-400">
      <h3 class="text-base text-ink-600 mb-2">还没有简历</h3>
      <p class="text-[13px] mb-4">导入你的简历开始求职之旅</p>
      <router-link to="/import" class="btn-primary inline-flex items-center gap-1.5 px-7 py-3 rounded-full text-[15px] font-semibold no-underline">
        导入简历
      </router-link>
    </div>

    <!-- 两栏布局：简历(左 1) | 分析(右 2) -->
    <div v-else class="flex gap-24 flex-col lg:flex-row">
      <!-- 左栏：我的简历 -->
      <div class="lg:w-1/3 lg:shrink-0">
        <div class="flex justify-between items-center mb-4 flex-wrap gap-2">
          <h2 class="text-[18px] font-bold text-ink-900">我的简历</h2>
          <router-link to="/import" class="btn-primary inline-flex items-center gap-1 px-3 py-1.5 rounded-full text-[12px] font-semibold no-underline">
            + 导入
          </router-link>
        </div>
        <div class="flex flex-col gap-2.5">
          <ResumeCard v-for="r in resumes" :key="r.id" :resume="r" @deleted="id => resumes = resumes.filter(x => x.id !== id)" />
        </div>
      </div>

      <!-- 右栏：最近分析 -->
      <div class="lg:w-2/3 min-w-0">
        <div class="flex justify-between items-center mb-4">
          <h2 class="text-[18px] font-bold text-ink-900">最近分析</h2>
        </div>
        <div v-if="analyses.length" class="flex flex-col gap-2">
          <AnalysisCard v-for="a in analyses" :key="a.id" :analysis="a" />
        </div>
        <div v-else class="text-center py-10 text-ink-300 text-[13px]">
          暂无分析记录，导入简历后开始分析 JD
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.btn-primary {
  background: var(--color-brand-600);
  color: #fff;
  transition: all 0.2s;
}
.btn-primary:hover {
  background: #6A3E1E;
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(122, 74, 40, 0.25);
}
</style>
