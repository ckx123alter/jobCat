<script setup>
import { useRouter } from 'vue-router'

defineProps({
  resume: { type: Object, required: true },
  show: { type: Boolean, default: false },
})

const emit = defineEmits(['close'])
const router = useRouter()
</script>

<template>
  <Teleport to="body">
    <div v-if="show" class="fixed inset-0 z-[2000] flex items-start justify-center pt-[10vh]" @click.self="emit('close')">
      <div class="absolute inset-0 bg-black/30"></div>
      <div class="relative bg-white rounded-2xl w-[90vw] max-w-[600px] max-h-[80vh] flex flex-col shadow-lg animate-[fadeIn_0.2s_ease]">
        <div class="bg-white border-b border-warm-100 px-6 py-4 flex justify-between items-center rounded-t-2xl shrink-0">
          <div>
            <div class="font-bold text-lg">{{ resume.name || '未命名' }}</div>
            <div class="text-xs text-ink-400">{{ resume.email }} {{ resume.phone ? '· ' + resume.phone : '' }}</div>
          </div>
          <button class="text-xl text-ink-400 hover:text-ink-900 px-2 py-1 cursor-pointer" @click="emit('close')">&times;</button>
        </div>
        <div class="p-6 overflow-y-auto">
          <!-- 教育 -->
          <div v-if="resume.education?.length" class="mb-4">
            <div class="text-xs font-bold text-ink-400 uppercase tracking-wide mb-2">教育背景</div>
            <div v-for="(edu, i) in resume.education" :key="i" class="mb-2">
              <div class="font-semibold text-sm">{{ edu.school }}</div>
              <div class="text-xs text-ink-600">{{ edu.major }} {{ edu.degree ? '· ' + edu.degree : '' }}</div>
              <div class="text-[11px] text-ink-400">{{ edu.duration }} {{ edu.location }}</div>
            </div>
          </div>

          <!-- 经历 -->
          <div v-if="resume.experience?.length" class="mb-4">
            <div class="text-xs font-bold text-ink-400 uppercase tracking-wide mb-2">工作/实习经历</div>
            <div v-for="(exp, i) in resume.experience" :key="i" class="mb-3">
              <div class="font-semibold text-sm">{{ exp.company }} <span v-if="exp.title" class="text-ink-600 font-normal">· {{ exp.title }}</span></div>
              <div class="text-[11px] text-ink-400">{{ exp.duration }} {{ exp.location }}</div>
              <div v-if="exp.description?.length" class="mt-1">
                <div v-for="(d, j) in exp.description" :key="j" class="text-xs text-ink-600 leading-relaxed">{{ d }}</div>
              </div>
            </div>
          </div>

          <!-- 项目 -->
          <div v-if="resume.projects?.length" class="mb-4">
            <div class="text-xs font-bold text-ink-400 uppercase tracking-wide mb-2">项目经历</div>
            <div v-for="(p, i) in resume.projects" :key="i" class="mb-2">
              <div class="font-semibold text-sm">{{ p.name }}</div>
              <div class="text-[11px] text-ink-400">{{ p.duration }} {{ p.role }}</div>
              <div v-if="p.description?.length" class="mt-1">
                <div v-for="(d, j) in p.description" :key="j" class="text-xs text-ink-600 leading-relaxed">{{ d }}</div>
              </div>
            </div>
          </div>

          <!-- 技能 -->
          <div v-if="resume.skills?.length" class="mb-4">
            <div class="text-xs font-bold text-ink-400 uppercase tracking-wide mb-2">技能</div>
            <div class="flex flex-wrap gap-1.5">
              <span v-for="(s, i) in resume.skills" :key="i" class="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-warm-100 text-ink-600">{{ s }}</span>
            </div>
          </div>

          <!-- 自我评价 -->
          <div v-if="resume.self_eval" class="mb-4">
            <div class="text-xs font-bold text-ink-400 uppercase tracking-wide mb-2">自我评价</div>
            <div class="text-xs text-ink-600 leading-relaxed">{{ resume.self_eval }}</div>
          </div>
        </div>
        <div class="bg-white border-t border-warm-100 px-6 py-3 flex gap-2 rounded-b-2xl shrink-0">
          <button class="flex-1 bg-brand-600 hover:bg-brand-700 text-white text-sm py-2 rounded-full font-semibold cursor-pointer border-none transition-colors" @click="emit('close'); router.push(`/resume/${resume.id}/jd`)">
            JD 分析
          </button>
          <button class="flex-1 border border-warm-200 text-ink-600 text-sm py-2 rounded-full font-semibold cursor-pointer hover:border-brand-600 hover:text-brand-600 transition-colors" @click="emit('close')">
            关闭
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
