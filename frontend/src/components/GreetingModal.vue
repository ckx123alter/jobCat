<script setup>
import { inject, onMounted } from 'vue'
import { useGreeting } from '../composables/useGreeting'

const props = defineProps({
  resumeId: { type: Number, required: true },
  analysis: { type: Object, default: null },
})

const emit = defineEmits(['close'])
const toast = inject('toast')

const { greetingLoading: loading, greetingData, generateGreeting } = useGreeting()

async function generate() {
  if (!props.analysis?.jd_content) {
    toast?.('请先完成JD分析', 'error')
    return
  }
  try {
    await generateGreeting(props.resumeId, props.analysis.jd_content, {
      companyName: props.analysis.company_name,
    })
  } catch (e) {
    toast?.('生成失败：' + e.message, 'error')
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

onMounted(() => {
  // 优先使用已存储的打招呼话术，否则重新生成
  if (props.analysis?.greeting?.greetings?.length) {
    greetingData.value = props.analysis.greeting
  } else {
    generate()
  }
})
</script>

<template>
  <Teleport to="body">
    <div class="fixed inset-0 z-[2000] flex items-center justify-center" @click.self="emit('close')">
      <div class="absolute inset-0 bg-black/30"></div>
      <div class="relative bg-white rounded-2xl w-[90vw] max-w-[520px] max-h-[80vh] flex flex-col animate-[fadeIn_0.2s_ease]">
        <!-- 固定头部 -->
        <div class="flex justify-between items-start p-6 pb-4 shrink-0">
          <div>
            <div class="text-xs text-ink-400">{{ analysis?.company_name }}</div>
            <div class="font-bold text-[15px]">{{ analysis?.jd_title }} · {{ analysis?.match_score }}分</div>
          </div>
          <button class="text-lg px-2 py-1 rounded-lg hover:bg-warm-100 cursor-pointer" @click="emit('close')">&times;</button>
        </div>

        <!-- 可滚动内容 -->
        <div class="px-6 pb-6 overflow-y-auto">
          <div v-if="loading" class="text-center py-8">
            <div class="w-6 h-6 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-3"></div>
            <div class="text-sm text-ink-400">正在生成...</div>
          </div>

          <div v-else-if="greetingData">
            <div v-if="greetingData.matching_points?.length" class="flex flex-wrap gap-1 mb-4">
              <span v-for="(p, i) in greetingData.matching_points" :key="i" class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold bg-brand-50 text-brand-600">
                {{ p }}
              </span>
            </div>

            <div v-for="(g, i) in (greetingData.greetings || [])" :key="i" class="bg-[#FAFAFA] border border-warm-100 rounded-lg overflow-hidden mb-2.5">
              <div class="flex justify-between items-center px-3.5 py-2.5 bg-white border-b border-warm-100">
                <span class="font-bold text-[13px]">{{ g.label || (g.length === '短' ? '简洁版' : (g.length === '长' ? '复杂版' : '标准版')) }}</span>
                <button class="btn-primary text-xs py-1 px-3 rounded-full" @click="copyText(g.content)">复制</button>
              </div>
              <div :ref="'greetingText' + i" class="text-sm leading-relaxed p-3 mx-2 my-2 bg-white border-l-[3px] border-l-brand-600 rounded-r-lg whitespace-pre-wrap">
                {{ g.content }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.btn-primary { background: var(--color-brand-600); color: #fff; border: none; cursor: pointer; transition: all 0.2s; border-radius: 9999px; }
.btn-primary:hover { background: #6A3E1E; }
</style>
