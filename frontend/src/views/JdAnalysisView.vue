<script setup>
import { ref, computed, onMounted, inject, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ScoreCircle from '../components/ScoreCircle.vue'
import DimensionCard from '../components/DimensionCard.vue'
import SuggestionCard from '../components/SuggestionCard.vue'
import { useGreeting } from '../composables/useGreeting'

const route = useRoute()
const router = useRouter()
const toast = inject('toast')
const resumeId = computed(() => Number(route.params.id))

const resume = ref(null)
const analyses = ref([])
const loading = ref(false)

// 步骤控制
const currentStep = ref(1) // 1=输入JD, 2=打招呼, 3=匹配分析
const STEPS = [
  { num: 1, label: '输入JD' },
  { num: 2, label: '打招呼' },
  { num: 3, label: '匹配分析' },
]

// 表单
const jdCompany = ref('')
const jdTitle = ref('')
const jdContent = ref('')

const JD_TEMPLATES = {
  ai_pm: { company: '腾讯', title: 'AI产品经理', content: '岗位职责：\n1. 负责AI产品的需求分析、功能设计和迭代规划\n2. 深入理解LLM、RAG等AI技术，能将技术能力转化为产品方案\n3. 与算法、工程团队紧密协作，推动产品从概念到上线\n4. 分析用户数据和市场趋势，持续优化产品体验\n5. 撰写PRD、产品原型设计\n\n任职要求：\n1. 本科及以上学历，计算机、AI相关专业优先\n2. 3年以上互联网产品经理经验，有AI产品经验优先\n3. 熟悉大模型应用开发流程，了解LangChain、Agent等技术\n4. 具备数据分析能力，熟练使用SQL、Python\n5. 优秀的沟通协作能力和项目管理能力\n6. 英语流利，有海外业务经验优先' },
  fullstack: { company: '字节跳动', title: '全栈开发工程师', content: '岗位职责：\n1. 负责公司核心产品的后端API设计与开发\n2. 参与前端页面开发，保证用户体验\n3. 设计数据库架构，优化查询性能\n4. 参与系统架构设计和技术选型\n5. 编写单元测试和技术文档\n\n任职要求：\n1. 计算机相关专业本科及以上学历\n2. 精通Python，熟悉FastAPI/Flask等Web框架\n3. 熟悉HTML/CSS/JavaScript，有React/Vue经验优先\n4. 熟悉MySQL/PostgreSQL数据库\n5. 有LLM/Agent相关开发经验优先\n6. 良好的代码规范和团队协作能力' },
  data_analyst: { company: '大疆', title: '数据分析师', content: '岗位职责：\n1. 负责业务数据的采集、清洗和分析\n2. 搭建数据可视化仪表盘\n3. 通过数据分析为业务决策提供支持\n4. 撰写数据分析报告\n\n任职要求：\n1. 统计学、数学、计算机相关专业\n2. 熟练使用Python（Pandas/NumPy/Scikit-learn）\n3. 熟悉SQL，有数据仓库经验\n4. 有数据可视化经验（Tableau/PowerBI等）\n5. 良好的商业思维和沟通能力' },
}

const latestAnalysis = computed(() => analyses.value[0] || null)

// 打招呼 composable
const { greetingLoading, greetingData, generateGreeting, resetGreeting } = useGreeting()

onMounted(async () => {
  try {
    const [r, a] = await Promise.all([
      fetch(`/api/resume/${resumeId.value}`).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() }),
      fetch(`/api/jd/history/${resumeId.value}`).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() }),
    ])
    resume.value = r
    analyses.value = Array.isArray(a) ? a : []

    const targetId = route.query.analysis_id
    if (targetId) {
      const target = analyses.value.find(x => x.id === Number(targetId))
      if (target) {
        jdContent.value = target.jd_content || ''
        jdCompany.value = target.company_name || ''
        jdTitle.value = target.jd_title || ''
        currentStep.value = 3
        return
      }
    }

  } catch (e) {
    toast?.('加载失败', 'error')
  }
})

// ===== 步骤操作 =====

// 步骤1 → 步骤2：进入打招呼并自动生成
async function goToGreeting() {
  if (!jdCompany.value.trim()) { toast?.('请输入公司名称', 'error'); return }
  if (!jdTitle.value.trim()) { toast?.('请输入职位名称', 'error'); return }
  if (!jdContent.value.trim()) { toast?.('请输入JD要求', 'error'); return }
  resetGreeting()
  currentStep.value = 2
  await doGenerateGreeting()
}

// 步骤2 → 步骤3：进入分析并自动触发
async function goToAnalysis() {
  currentStep.value = 3
  await analyzeJD()
}

// 回退
function goBack() {
  currentStep.value = Math.max(1, currentStep.value - 1)
}

// 步骤2：生成打招呼话术
async function doGenerateGreeting() {
  try {
    await generateGreeting(resumeId.value, jdContent.value, {
      companyName: jdCompany.value,
    })
  } catch (e) {
    toast?.('生成失败：' + e.message, 'error')
  }
}

// 步骤3：JD 分析
async function analyzeJD() {
  if (!jdContent.value.trim()) { toast?.('请输入JD内容', 'error'); return }
  loading.value = true
  try {
    const form = new FormData()
    form.append('resume_id', resumeId.value)
    form.append('jd_content', jdContent.value)
    form.append('company_name', jdCompany.value)
    form.append('jd_title', jdTitle.value)
    const res = await fetch('/api/jd/analyze', { method: 'POST', body: form })
    if (!res.ok) { const e = await res.json(); throw new Error(e.detail || `HTTP ${res.status}`) }
    const data = await res.json()
    toast?.('分析完成！匹配度：' + data.match_score + '分 · ' + (data.analysis?.match_grade || data.match_grade || 'B') + '级', 'success')
    analyses.value.unshift(data)

    // 保存打招呼话术到分析记录
    if (greetingData.value && data.id) {
      try {
        const gform = new FormData()
        gform.append('greeting', JSON.stringify(greetingData.value))
        await fetch(`/api/jd/analysis/${data.id}/save-greeting`, { method: 'POST', body: gform })
        data.greeting = greetingData.value
      } catch {
        console.warn('保存打招呼话术失败')
      }
    }
  } catch (e) {
    toast?.('分析失败：' + e.message, 'error')
  } finally {
    loading.value = false
  }
}

function fillTemplate(key) {
  const tmpl = JD_TEMPLATES[key]
  if (!tmpl) return
  jdCompany.value = tmpl.company || ''
  jdTitle.value = tmpl.title
  jdContent.value = tmpl.content
}

async function loadAnalysis(id) {
  try {
    const data = await fetch(`/api/jd/analysis/${id}`).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
    jdTitle.value = data.jd_title
    jdContent.value = data.jd_content
    jdCompany.value = data.company_name || ''
    currentStep.value = 3
  } catch {
    console.warn('加载分析记录失败')
  }
}



async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text)
    toast?.('已复制到剪贴板', 'success')
  } catch {
    const ta = document.createElement('textarea')
    ta.value = text
    ta.style.cssText = 'position:fixed;opacity:0'
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
    toast?.('已复制', 'success')
  }
}

function goToInterview() {
  const analysisId = latestAnalysis.value?.id
  if (analysisId) {
    router.push(`/resume/${resumeId.value}/interview?analysis_id=${analysisId}`)
  }
}


// JD标题自动提取
function extractTitle(content) {
  if (!content?.trim()) return
  const lines = content.trim().split('\n')
  for (const line of lines.slice(0, 5)) {
    const trimmed = line.trim()
    if (trimmed && trimmed.length < 60) {
      jdTitle.value = trimmed
      return
    }
  }
}
let extractTimer = null
watch(jdContent, (val) => {
  if (!jdTitle.value || jdTitle.value === '未命名职位') {
    clearTimeout(extractTimer)
    extractTimer = setTimeout(() => extractTitle(val), 600)
  }
})
</script>

<template>
  <div class="max-w-6xl mx-auto px-5 py-7">
    <!-- Header -->
    <div class="flex items-center gap-3 mb-5">
      <button class="btn-outline text-xs py-1.5 px-3 rounded-full border border-warm-200 text-ink-600 cursor-pointer" @click="$router.back()">← 返回</button>
      <h2 class="text-[22px] font-bold text-ink-900">JD 分析</h2>
    </div>

    <!-- 步骤指示器 -->
    <div class="flex items-center justify-center mb-7 gap-0">
      <template v-for="(step, i) in STEPS" :key="step.num">
        <div class="flex items-center gap-2">
          <div
            class="w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold transition-all"
            :class="{
              'bg-brand-600 text-white': currentStep === step.num,
              'bg-success-500 text-white': currentStep > step.num,
              'bg-warm-100 text-ink-400': currentStep < step.num,
            }"
          >
            <span v-if="currentStep > step.num">✓</span>
            <span v-else>{{ step.num }}</span>
          </div>
          <span
            class="text-sm font-semibold transition-colors"
            :class="{
              'text-brand-600': currentStep === step.num,
              'text-success-500': currentStep > step.num,
              'text-ink-400': currentStep < step.num,
            }"
          >{{ step.label }}</span>
        </div>
        <div
          v-if="i < STEPS.length - 1"
          class="w-12 h-[3px] mx-2 rounded-full transition-colors"
          :class="currentStep > step.num ? 'bg-success-500' : 'bg-warm-200'"
        ></div>
      </template>
    </div>

    <div class="flex gap-5 flex-wrap">
      <!-- ========== 左侧：步骤内容 ========== -->
      <div class="flex-1 min-w-[300px]">

        <!-- 步骤 1：输入 JD -->
        <div v-show="currentStep === 1" class="bg-white rounded-xl border border-warm-200 shadow-sm">
          <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">步骤一：输入职位描述 (JD)</div>
          <div class="p-5">
            <div class="mb-3.5">
              <label class="block text-xs font-semibold text-ink-600 mb-1.5">公司名称</label>
              <input v-model="jdCompany" class="form-control w-full px-3.5 py-2.5 rounded-lg border border-warm-200 text-[13px]" placeholder="请输入公司名称" />
            </div>
            <div class="mb-3.5">
              <label class="block text-xs font-semibold text-ink-600 mb-1.5">职位名称</label>
              <input v-model="jdTitle" class="form-control w-full px-3.5 py-2.5 rounded-lg border border-warm-200 text-[13px]" placeholder="请输入职位名称" />
            </div>
            <div class="mb-3.5">
              <label class="block text-xs font-semibold text-ink-600 mb-1.5">JD 要求</label>
              <textarea v-model="jdContent" class="form-control w-full px-3.5 py-2.5 rounded-lg border border-warm-200 text-[13px] min-h-[250px]" placeholder="粘贴职位描述全文..."></textarea>
            </div>
            <div class="flex justify-end">
              <button
                class="btn-primary text-sm py-2 px-6 rounded-full font-semibold disabled:opacity-50"
                :disabled="!jdContent.trim()"
                @click="goToGreeting"
              >
                生成打招呼话术 →
              </button>
            </div>
          </div>
        </div>

        <!-- 步骤 2：打招呼 -->
        <div v-show="currentStep === 2" class="bg-white rounded-xl border border-warm-200 shadow-sm">
          <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">步骤二：生成打招呼话术</div>
          <div class="p-5">
            <!-- JD 摘要 -->
            <div class="bg-warm-50 rounded-lg p-3.5 mb-4">
              <div class="text-xs text-ink-400">目标岗位</div>
              <div class="font-semibold text-sm">{{ jdCompany || '未填写公司' }} · {{ jdTitle || '未填写职位' }}</div>
            </div>

            <!-- 生成中 -->
            <div v-if="greetingLoading" class="text-center py-8">
              <div class="w-6 h-6 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-3"></div>
              <div class="text-sm text-ink-400">正在生成打招呼话术...</div>
            </div>

            <!-- 生成结果 -->
            <template v-if="greetingData && !greetingLoading">
              <div v-if="greetingData.matching_points?.length" class="flex flex-wrap gap-1 mb-4">
                <span v-for="(p, i) in greetingData.matching_points" :key="i" class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold bg-brand-50 text-brand-600">
                  {{ p }}
                </span>
              </div>

              <div v-for="(g, i) in (greetingData.greetings || [])" :key="i" class="bg-[#FAFAFA] border border-warm-100 rounded-lg overflow-hidden mb-2.5">
                <div class="flex justify-between items-center px-3.5 py-2.5 bg-white border-b border-warm-100">
                  <span class="font-bold text-[13px]">{{ g.label || (g.length === '短' ? '简洁版' : '标准版') }}</span>
                  <button class="btn-primary text-xs py-1 px-3 rounded-full" @click="copyText(g.content)">复制</button>
                </div>
                <div class="text-sm leading-relaxed p-3 mx-2 my-2 bg-white border-l-[3px] border-l-brand-600 rounded-r-lg whitespace-pre-wrap">
                  {{ g.content }}
                </div>
              </div>

              <!-- 底部按钮（仅在生成完成后显示） -->
              <div class="flex justify-between mt-5 pt-4 border-t border-warm-100">
                <button class="btn-outline text-sm py-2 px-5 rounded-full" @click="goBack">← 上一步</button>
                <button
                  class="btn-primary text-sm py-2 px-6 rounded-full font-semibold"
                  @click="goToAnalysis"
                >
                  开始JD匹配分析 →
                </button>
              </div>
            </template>
          </div>
        </div>

        <!-- 步骤 3：JD 匹配分析 -->
        <div v-show="currentStep === 3" class="min-w-0 flex-1">
          <!-- 分析中 -->
          <div v-if="loading" class="bg-white rounded-xl border border-warm-200 shadow-sm p-10 text-center">
            <div class="w-10 h-10 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-3.5"></div>
            <div class="font-semibold">智能体思考中...</div>
            <div class="text-xs text-ink-400">六维度评分 + 匹配等级 + 优化建议，约需 10-30 秒</div>
          </div>

          <!-- 分析完成后：与 AnalysisResultView 排版一致 -->
          <template v-if="latestAnalysis && !loading">
            <!-- 总分数 + JD 要求 -->
            <div class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5 p-5">
              <div class="flex items-start gap-8 flex-wrap">
                <ScoreCircle :score="latestAnalysis.match_score" />
                <div class="flex-1 min-w-[300px] text-left">
                  <div class="flex items-center gap-3 mb-2">
                    <span v-if="jdCompany" class="text-sm font-semibold text-ink-900">{{ jdCompany }}</span>
                    <span class="text-sm text-ink-600">{{ jdTitle }}</span>
                    <span class="text-[11px] text-ink-400">{{ latestAnalysis.created_at?.slice(0, 16) }}</span>
                  </div>
                  <pre class="text-[13px] text-ink-700 leading-relaxed whitespace-pre-wrap bg-warm-50 rounded-lg p-4 max-h-[360px] overflow-y-auto">{{ jdContent || '未填写' }}</pre>
                </div>
              </div>

              <!-- 六维度 -->
              <div v-if="latestAnalysis.analysis?.score_breakdown" class="grid grid-cols-3 gap-2.5 mt-5 text-left">
                <DimensionCard
                  v-for="(dim, name) in latestAnalysis.analysis.score_breakdown"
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
                  <div v-for="(s, i) in (latestAnalysis.analysis?.strengths || [])" :key="i" class="py-1.5 border-b border-warm-100 text-[13px] last:border-0">{{ s }}</div>
                </div>
              </div>
              <div class="flex-1 min-w-[220px] bg-white rounded-xl border border-warm-200 shadow-sm">
                <div class="text-sm font-semibold text-danger-500 px-5 py-3.5 border-b border-warm-100">不足</div>
                <div class="p-5">
                  <div v-for="(w, i) in (latestAnalysis.analysis?.weaknesses || [])" :key="i" class="py-1.5 border-b border-warm-100 text-[13px] last:border-0">{{ w }}</div>
                </div>
              </div>
            </div>

            <!-- 关键差距 -->
            <div v-if="latestAnalysis.analysis?.critical_gaps" class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5">
              <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">关键差距分析</div>
              <div class="p-5 flex gap-4 flex-wrap">
                <div v-if="latestAnalysis.analysis.critical_gaps.must_have_missing?.length" class="flex-1 min-w-[220px]">
                  <div class="font-bold text-danger-500 mb-2">JD 要求但简历缺失</div>
                  <div v-for="(item, i) in latestAnalysis.analysis.critical_gaps.must_have_missing" :key="i" class="py-1.5 px-2.5 bg-danger-50/50 rounded-md mb-1 text-[13px]">{{ item }}</div>
                </div>
                <div v-if="latestAnalysis.analysis.critical_gaps.nice_to_have_extra?.length" class="flex-1 min-w-[220px]">
                  <div class="font-bold text-success-500 mb-2">简历亮点（JD未要求但加分）</div>
                  <div v-for="(item, i) in latestAnalysis.analysis.critical_gaps.nice_to_have_extra" :key="i" class="py-1.5 px-2.5 bg-success-50/50 rounded-md mb-1 text-[13px]">{{ item }}</div>
                </div>
              </div>
            </div>

            <!-- 简历修改建议 -->
            <div v-if="latestAnalysis.analysis?.resume_suggestions?.length" class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5">
              <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100 flex justify-between items-center">
                <span>简历修改建议</span>
              </div>
              <div class="p-5">
                <SuggestionCard v-for="(s, i) in latestAnalysis.analysis.resume_suggestions" :key="i" :suggestion="s" />
              </div>
            </div>

            <!-- 底部按钮 -->
            <div class="flex justify-between items-center flex-wrap gap-2">
              <button class="btn-outline text-sm py-2 px-5 rounded-full" @click="goBack">← 上一步</button>
              <button
                class="btn-primary text-sm py-2 px-5 rounded-full font-semibold"
                @click="goToInterview"
              >
                开始模拟面试 →
              </button>
            </div>
          </template>
        </div>

        <!-- 快速模板（步骤1下方） -->
        <div v-if="currentStep === 1" class="bg-white rounded-xl border border-warm-200 shadow-sm mt-4">
          <div class="text-[13px] font-semibold px-5 py-3.5 border-b border-warm-100">快速填充模板</div>
          <div class="p-5 flex flex-wrap gap-1.5">
            <button class="btn-outline text-xs py-1.5 px-3 rounded-full" @click="fillTemplate('ai_pm')">AI产品经理</button>
            <button class="btn-outline text-xs py-1.5 px-3 rounded-full" @click="fillTemplate('fullstack')">全栈开发</button>
            <button class="btn-outline text-xs py-1.5 px-3 rounded-full" @click="fillTemplate('data_analyst')">数据分析师</button>
          </div>
        </div>

      </div>

    </div>
  </div>
</template>

<style scoped>
.form-control:focus { outline: none; border-color: var(--color-brand-600); box-shadow: 0 0 0 3px rgba(122, 74, 40, 0.12); }
.btn-primary { background: var(--color-brand-600); color: #fff; border: none; cursor: pointer; transition: all 0.2s; }
.btn-primary:hover:not(:disabled) { background: #6A3E1E; }
.btn-outline { background: transparent; border: 1.5px solid var(--color-warm-200); color: var(--color-ink-600); border-radius: 9999px; cursor: pointer; transition: all 0.2s; font-size: 12px; padding: 5px 12px; }
.btn-outline:hover { border-color: var(--color-brand-600); color: var(--color-brand-600); }
</style>
