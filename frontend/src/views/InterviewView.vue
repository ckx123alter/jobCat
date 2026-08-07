<script setup>
import { ref, computed, onMounted, inject, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import ChatMessage from '../components/ChatMessage.vue'
import ScoreCircle from '../components/ScoreCircle.vue'

const route = useRoute()
const toast = inject('toast')
const resumeId = computed(() => Number(route.params.id))

const resume = ref(null)
const jdContent = ref('')
const analysisCompany = ref('')
const analysisJobTitle = ref('')
const prepGuide = ref(null)
const prepCollapsed = ref(false)
const analysisId = ref(null)

// 面试状态
const MESSAGES = ref([])
const ROUND_LABELS = { hr: '第一轮：HR面试', business: '第二轮：业务主管面试', executive: '第三轮：高管终面' }
const state = ref({
  rounds: ['hr', 'business', 'executive'],
  currentRoundIndex: 0,
  currentQuestionIndex: 0,
  questions: {},
  history: [],
  scope: 'full',
  started: false,
  loading: false,
  generatingReport: false,
  report: null,
})

const chatArea = ref(null)
const answerInput = ref('')
const interviewScope = ref('full')

// 加载
onMounted(async () => {
  try {
    resume.value = await fetch(`/api/resume/${resumeId.value}`).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
  } catch (e) {
    toast?.('简历加载失败：' + e.message, 'error')
  }
  // 从 analysis_id 加载 JD 和已有的面试准备指南
  analysisId.value = route.query.analysis_id || null
  if (analysisId.value) {
    try {
      const data = await fetch(`/api/jd/analysis/${analysisId.value}`).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() })
      jdContent.value = data.jd_content || ''
      analysisCompany.value = data.company_name || ''
      analysisJobTitle.value = data.jd_title || ''
      prepGuide.value = data.interview_prep || data.analysis?.interview_prep || null
      // 如果已面试且 view=report，直接显示报告
      const viewMode = route.query.view
      if (data.interview_status === 'interviewed') {
        if (viewMode === 'report' && data.interview_report?.overall_score) {
          state.value.report = data.interview_report
        }
      }
    } catch {
      console.warn('加载面试准备数据失败')
    }
  }
})

// 下载面试指南为 Word
function downloadWord() {
  if (!prepGuide.value) return
  const g = prepGuide.value
  let html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8"><style>body{font-family:'Microsoft YaHei',sans-serif;font-size:14px;line-height:1.8;padding:40px}h2{font-size:18px;border-bottom:1px solid #ddd;padding-bottom:8px}h3{font-size:15px;margin-top:16px}.q{margin-bottom:12px}.a{color:#666;font-size:13px;margin-bottom:8px}.tag{display:inline-block;background:#FEF7EF;color:#7A4A28;padding:2px 10px;border-radius:12px;font-size:11px;margin-top:4px}.risk{color:#E8943A}</style></head><body>`
  html += `<h2>面试准备指南</h2>`

  if (g.self_introduction) {
    html += `<h3>自我介绍模板</h3><p>${g.self_introduction}</p>`
  }
  if (g.risk_points?.length) {
    html += `<h3>面试风险点</h3>`
    g.risk_points.forEach(r => { html += `<p class="risk">- ${r}</p>` })
  }
  if (g.technical_questions?.length) {
    html += `<h3>技术面试问题</h3>`
    g.technical_questions.forEach(q => {
      html += `<div class="q"><strong>Q: ${q.question}</strong></div>`
      html += `<div class="a">参考回答：${q.reference_answer}</div>`
      if (q.related_skill) html += `<span class="tag">${q.related_skill}</span>`
    })
  }
  if (g.behavioral_questions?.length) {
    html += `<h3>行为面试问题</h3>`
    g.behavioral_questions.forEach(q => {
      html += `<div class="q"><strong>Q: ${q.question}</strong></div>`
      html += `<div class="a">参考回答：${q.reference_answer}</div>`
    })
  }
  if (g.questions_to_ask?.length) {
    html += `<h3>可以反问面试官的问题</h3><ul>`
    g.questions_to_ask.forEach(q => { html += `<li>${q}</li>` })
    html += `</ul>`
  }
  html += `</body></html>`

  const blob = new Blob([html], { type: 'application/msword' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  const company = analysisCompany.value || '未知公司'
  const title = analysisJobTitle.value || '未知职位'
  a.download = `面试准备指南-${company}-${title}.doc`
  a.click()
  URL.revokeObjectURL(url)
  toast?.('下载成功', 'success')
}

// 开始面试
async function startInterview() {
  if (!jdContent.value.trim()) {
    toast?.('请输入或通过JD分析页带入目标岗位JD', 'error')
    return
  }
  state.value.scope = interviewScope.value
  if (state.value.scope !== 'full') {
    state.value.rounds = [state.value.scope]
  }
  state.value.currentRoundIndex = 0
  state.value.currentQuestionIndex = 0
  state.value.questions = {}
  state.value.history = []
  state.value.started = true
  state.value.loading = true
  state.value.report = null
  MESSAGES.value = []
  prepCollapsed.value = true
  await loadRoundQuestions(0)
}

async function loadRoundQuestions(idx) {
  if (idx >= state.value.rounds.length) {
    await generateReport()
    return
  }
  const roundKey = state.value.rounds[idx]
  state.value.loading = true
  try {
    const form = new FormData()
    form.append('resume_id', resumeId.value)
    form.append('jd_content', jdContent.value)
    form.append('round_name', roundKey)
    const res = await fetch('/api/interview/questions', { method: 'POST', body: form })
    if (!res.ok) { const e = await res.json(); throw new Error(e.detail || `HTTP ${res.status}`) }
    const data = await res.json()
    state.value.questions[roundKey] = data.questions || []
    state.value.currentQuestionIndex = 0
    state.value.loading = false
    addSystemMsg(data.round_instructions || `开始${ROUND_LABELS[roundKey]}`)
    setTimeout(askQuestion, 1500)
  } catch (e) {
    toast?.('题目生成失败：' + e.message, 'error')
    state.value.loading = false
  }
}

function askQuestion() {
  const key = state.value.rounds[state.value.currentRoundIndex]
  const qs = state.value.questions[key] || []
  const i = state.value.currentQuestionIndex
  if (i >= qs.length) {
    addSystemMsg('这一轮面试到此结束。感谢你的回答！')
    state.value.history.push({ type: 'round_end', round: key })
    setTimeout(() => {
      state.value.currentRoundIndex++
      state.value.loading = true
      loadRoundQuestions(state.value.currentRoundIndex)
    }, 2000)
    return
  }
  const q = qs[i]
  MESSAGES.value.push({ type: 'interviewer', text: q.question, category: q.category })
  nextTick(scrollToBottom)
}

function submitAnswer() {
  const text = answerInput.value.trim()
  if (!text) { toast?.('请输入你的回答', 'error'); return }

  const key = state.value.rounds[state.value.currentRoundIndex]
  const qs = state.value.questions[key] || []
  const q = qs[state.value.currentQuestionIndex]

  MESSAGES.value.push({ type: 'user', text })
  state.value.history.push({
    type: 'answer', round: key, question: q.question,
    category: q.category, answer: text,
    reference_answer: q.reference_answer, tips: q.tips,
  })
  answerInput.value = ''
  state.value.currentQuestionIndex++
  setTimeout(askQuestion, 800)
}

function skipQuestion() {
  const key = state.value.rounds[state.value.currentRoundIndex]
  const qs = state.value.questions[key] || []
  const q = qs[state.value.currentQuestionIndex]
  addSystemMsg('[跳过] 跳过此题')
  state.value.history.push({ type: 'skipped', round: key, question: q.question, category: q.category })
  state.value.currentQuestionIndex++
  setTimeout(askQuestion, 500)
}

async function endInterview() {
  if (!confirm('确定要结束面试吗？将基于已完成的回答生成报告。')) return
  addSystemMsg('面试结束，正在生成评估报告...')
  await generateReport()
}

async function generateReport() {
  state.value.loading = true
  state.value.generatingReport = true
  const log = state.value.history
    .filter(h => h.type === 'answer')
    .map((h, i) => `Q${i+1} [${h.round}][${h.category}]: ${h.question}\nA${i+1}: ${h.answer}`)
    .join('\n\n')

  try {
    const form = new FormData()
    form.append('resume_id', resumeId.value)
    form.append('interview_log', log)
    if (analysisId.value) {
      form.append('analysis_id', analysisId.value)
    }
    const res = await fetch('/api/interview/report', { method: 'POST', body: form })
    if (!res.ok) { const e = await res.json(); throw new Error(e.detail || `HTTP ${res.status}`) }
    const data = await res.json()
    state.value.report = data
    toast?.('面试报告已生成！', 'success')
  } catch (e) {
    toast?.('报告生成失败：' + e.message, 'error')
  } finally {
    state.value.loading = false
  }
}

function addSystemMsg(text) {
  MESSAGES.value.push({ type: 'system', text })
  nextTick(scrollToBottom)
}

function scrollToBottom() {
  if (chatArea.value) {
    chatArea.value.scrollTop = chatArea.value.scrollHeight
  }
}

function getRoundName(k) { return ROUND_LABELS[k] || k }

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey && state.value.started && !state.value.report) {
    e.preventDefault()
    submitAnswer()
  }
}
</script>

<template>
  <div class="max-w-6xl mx-auto px-5 py-7">
    <!-- 返回 -->
    <div class="flex items-center gap-3 mb-6">
      <button class="btn-outline text-xs py-1.5 px-3 rounded-full border border-warm-200 text-ink-600 cursor-pointer" @click="$router.back()">← 返回</button>
      <h2 class="text-[22px] font-bold text-ink-900">{{ state.report ? '面试结果' : '模拟面试' }}</h2>
    </div>

    <!-- 可折叠的面试准备指南 -->
    <div v-if="prepGuide && !state.report" class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5">
      <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100 flex justify-between items-center cursor-pointer" @click="prepCollapsed = !prepCollapsed">
        <span>面试准备指南</span>
        <span class="flex items-center gap-2">
          <button v-if="!state.report" class="border border-warm-200 text-ink-600 text-xs py-1 px-2.5 rounded-full hover:border-brand-600 hover:text-brand-600 transition-colors" @click.stop="downloadWord">下载Word</button>
          <span class="text-ink-400 transition-transform" :class="{ 'rotate-180': !prepCollapsed }">&#9660;</span>
        </span>
      </div>
      <div v-show="!prepCollapsed" class="p-5">
        <!-- 自我介绍 -->
        <div v-if="prepGuide.self_introduction" class="mb-4">
          <div class="font-bold text-sm mb-1.5">自我介绍模板</div>
          <div class="bg-warm-50 p-3 rounded-lg text-[12.5px] leading-relaxed">{{ prepGuide.self_introduction }}</div>
        </div>

        <!-- 风险点 -->
        <div v-if="prepGuide.risk_points?.length" class="mb-4">
          <div class="font-bold text-sm mb-1.5 text-warning-500">面试风险点</div>
          <div v-for="(rp, i) in prepGuide.risk_points" :key="i" class="text-xs py-1">- {{ rp }}</div>
        </div>

        <!-- 技术问题 -->
        <div v-if="prepGuide.technical_questions?.length" class="mb-4">
          <div class="font-bold text-sm mb-2.5">技术面试问题</div>
          <div v-for="(q, i) in prepGuide.technical_questions" :key="i" class="bg-white border border-warm-200 rounded-lg p-3.5 mb-2.5">
            <div class="font-bold text-ink-900 mb-1.5">Q: {{ q.question }}</div>
            <div class="text-xs text-ink-600 leading-relaxed"><strong>参考回答：</strong>{{ q.reference_answer }}</div>
            <span v-if="q.related_skill" class="inline-block mt-1.5 px-2.5 py-0.5 rounded-xl text-[11px] font-semibold bg-brand-50 text-brand-600">{{ q.related_skill }}</span>
          </div>
        </div>

        <!-- 行为问题 -->
        <div v-if="prepGuide.behavioral_questions?.length" class="mb-4">
          <div class="font-bold text-sm mb-2.5">行为面试问题</div>
          <div v-for="(q, i) in prepGuide.behavioral_questions" :key="i" class="bg-white border border-warm-200 rounded-lg p-3.5 mb-2.5">
            <div class="font-bold text-ink-900 mb-1.5">Q: {{ q.question }}</div>
            <div class="text-xs text-ink-600 leading-relaxed"><strong>参考回答：</strong>{{ q.reference_answer }}</div>
          </div>
        </div>

        <!-- 反问建议 -->
        <div v-if="prepGuide.questions_to_ask?.length" class="mb-4">
          <div class="font-bold text-sm mb-2">可以反问面试官的问题</div>
          <ul class="list-disc pl-5">
            <li v-for="(q, i) in prepGuide.questions_to_ask" :key="i" class="mb-1 text-[13px]">{{ q }}</li>
          </ul>
        </div>
      </div>
    </div>

    <!-- 面试开始前 -->
    <div v-if="!state.started && !state.report" class="bg-white rounded-xl border border-warm-200 shadow-sm">
      <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">开始面试</div>
      <div class="p-5">
        <div class="mb-3.5">
          <label class="block text-xs font-semibold text-ink-600 mb-1.5">面试范围</label>
          <select v-model="interviewScope" class="form-control w-full px-3.5 py-2.5 rounded-lg border border-warm-200 text-[13px] bg-white">
            <option value="full">完整三轮（HR - 业务主管 - 高管）约30-45分钟</option>
            <option value="hr">仅第一轮：HR面试</option>
            <option value="business">仅第二轮：业务主管面试</option>
            <option value="executive">仅第三轮：高管终面</option>
          </select>
        </div>
        <button class="btn-primary w-full py-3 rounded-full text-[15px] font-semibold" @click="startInterview">开始面试</button>
      </div>
    </div>

    <!-- 加载中 -->
    <div v-if="state.loading" class="text-center py-10">
      <div class="w-10 h-10 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-4"></div>
      <div class="font-semibold text-sm text-ink-600">{{ state.generatingReport ? '正在分析面试结果...' : '正在准备面试题目...' }}</div>
    </div>

    <!-- 面试进行中 -->
    <div v-if="state.started && !state.report && !state.loading">
      <!-- 状态栏 -->
      <div class="bg-white rounded-xl border border-warm-200 shadow-sm mb-4 p-3 flex justify-between items-center">
        <div>
          <span class="font-bold text-sm">{{ getRoundName(state.rounds[state.currentRoundIndex]) }}</span>
          <span class="text-[11px] text-ink-400 ml-2">第 {{ state.currentQuestionIndex + 1 }}/{{ (state.questions[state.rounds[state.currentRoundIndex]] || []).length }} 题</span>
        </div>
        <div class="flex gap-2">
          <button class="btn-outline text-xs py-1.5 px-3 rounded-full" @click="skipQuestion">跳过</button>
          <button class="bg-danger-500 text-white text-xs py-1.5 px-3 rounded-full cursor-pointer" @click="endInterview">结束面试</button>
        </div>
      </div>

      <!-- 聊天区 -->
      <div ref="chatArea" class="max-h-[55vh] overflow-y-auto mb-4">
        <ChatMessage v-for="(m, i) in MESSAGES" :key="i" :type="m.type" :text="m.text" :category="m.category" />
      </div>

      <!-- 输入区 -->
      <div class="bg-white rounded-xl border border-warm-200 shadow-sm">
        <div class="p-4">
          <textarea v-model="answerInput" class="form-control w-full px-3.5 py-2.5 rounded-lg border border-warm-200 text-[13px] min-h-[80px]" placeholder="输入你的回答..." @keydown="handleKeydown"></textarea>
          <button class="btn-primary w-full mt-2 py-2.5 rounded-full text-[13px] font-semibold" @click="submitAnswer">提交回答</button>
        </div>
      </div>
    </div>

    <!-- 面试报告 -->
    <div v-if="state.report">
      <div class="bg-white rounded-xl border border-warm-200 shadow-sm mb-5 text-center p-5">
        <div class="flex items-center justify-center gap-8 flex-wrap">
          <ScoreCircle :score="state.report.overall_score" />
          <div class="text-left">
            <div class="font-bold text-lg">面试综合评分：{{ state.report.overall_grade }}</div>
            <div class="mt-1.5">
              <span
                class="inline-block px-3.5 py-1.5 rounded-xl text-[13px] font-semibold"
                :class="{
                  'bg-success-50 text-success-500': state.report.hiring_recommendation === '建议录用',
                  'bg-warning-50 text-warning-500': state.report.hiring_recommendation === '谨慎录用',
                  'bg-brand-50 text-brand-600': state.report.hiring_recommendation !== '建议录用' && state.report.hiring_recommendation !== '谨慎录用',
                }"
              >
                {{ state.report.hiring_recommendation }}
              </span>
            </div>
            <div class="text-[13px] text-ink-600 mt-2 max-w-[350px]">{{ state.report.summary }}</div>
          </div>
        </div>
        <!-- 维度评分 -->
        <div v-if="state.report.dimension_scores" class="grid grid-cols-3 gap-2.5 mt-5 text-left">
          <div v-for="(score, dim) in state.report.dimension_scores" :key="dim" class="bg-[#FAFAFA] rounded-lg p-2.5 border border-warm-100">
            <div class="flex justify-between items-center mb-1">
              <span class="text-[11px] font-semibold text-ink-600">{{ dim }}</span>
              <span class="text-xs font-bold" :class="{ 'text-success-500': score >= 80, 'text-warning-500': score >= 60, 'text-danger-500': score < 60 }">{{ score }}</span>
            </div>
            <div class="h-1.5 bg-warm-200 rounded-full overflow-hidden">
              <div class="h-full rounded-full" :class="{ 'bg-success-500': score >= 80, 'bg-warning-500': score >= 60, 'bg-danger-500': score < 60 }" :style="{ width: score + '%' }"></div>
            </div>
          </div>
        </div>
      </div>

      <!-- 各轮反馈 -->
      <div v-for="(round, ri) in (state.report.rounds || [])" :key="ri" class="bg-white rounded-xl border border-warm-200 shadow-sm mb-4">
        <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">{{ round.name }} - 评分：{{ round.score }}/100</div>
        <div class="p-5">
          <div v-for="(fb, fi) in (round.feedback || [])" :key="fi" class="bg-white border border-warm-200 rounded-lg p-3.5 mb-2.5">
            <div class="font-bold text-ink-900 mb-1.5">Q: {{ fb.question }}</div>
            <div class="text-xs my-1.5"><strong>你的回答：</strong>{{ fb.user_answer_summary }}</div>
            <div class="flex gap-3 my-1.5 flex-wrap">
              <span class="text-xs text-success-500">[+] {{ fb.strength }}</span>
              <span class="text-xs text-danger-500">[-] {{ fb.weakness }}</span>
              <span class="text-[11px] text-ink-400">评分：{{ fb.score }}/10</span>
            </div>
            <div class="text-xs text-ink-600 leading-relaxed"><strong>参考回答：</strong>{{ fb.reference_answer }}</div>
            <div class="text-[11px] text-brand-600 mt-1">[Tip] {{ fb.tips }}</div>
          </div>
        </div>
      </div>

      <!-- 优势/不足 -->
      <div class="flex gap-4 mb-4 flex-wrap">
        <div class="flex-1 min-w-[220px] bg-white rounded-xl border border-warm-200 shadow-sm">
          <div class="text-sm font-semibold text-success-500 px-5 py-3.5 border-b border-warm-100">整体优势</div>
          <div class="p-5"><div v-for="(s, i) in (state.report.overall_strengths || [])" :key="i" class="py-1 text-[13px]">[+] {{ s }}</div></div>
        </div>
        <div class="flex-1 min-w-[220px] bg-white rounded-xl border border-warm-200 shadow-sm">
          <div class="text-sm font-semibold text-danger-500 px-5 py-3.5 border-b border-warm-100">整体不足</div>
          <div class="p-5"><div v-for="(w, i) in (state.report.overall_weaknesses || [])" :key="i" class="py-1 text-[13px]">[-] {{ w }}</div></div>
        </div>
      </div>

      <!-- 行动清单 -->
      <div v-if="state.report.action_plan?.length" class="bg-white rounded-xl border border-warm-200 shadow-sm mb-4">
        <div class="text-sm font-semibold px-5 py-3.5 border-b border-warm-100">备考行动清单</div>
        <div class="p-5"><ol class="pl-5"><li v-for="(a, i) in state.report.action_plan" :key="i" class="py-1 text-[13px]">{{ a }}</li></ol></div>
      </div>

    </div>
  </div>
</template>

<style scoped>
.form-control:focus { outline: none; border-color: var(--color-brand-600); box-shadow: 0 0 0 3px rgba(122, 74, 40, 0.12); }
.btn-primary { background: var(--color-brand-600); color: #fff; border: none; cursor: pointer; transition: all 0.2s; }
.btn-primary:hover { background: #6A3E1E; }
.btn-outline { background: transparent; border: 1.5px solid var(--color-warm-200); color: var(--color-ink-600); border-radius: 9999px; cursor: pointer; transition: all 0.2s; font-size: 12px; padding: 5px 12px; }
.btn-outline:hover { border-color: var(--color-brand-600); color: var(--color-brand-600); }
</style>
