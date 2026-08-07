<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import FileUpload from '../components/FileUpload.vue'

const router = useRouter()
const parsedId = ref(null)

function onUploaded(data) {
  parsedId.value = data.id
}

function onDeleted() {
  parsedId.value = null
}

function goToAnalysis() {
  if (parsedId.value) {
    router.push(`/resume/${parsedId.value}/jd`)
  }
}
</script>

<template>
  <div class="max-w-4xl mx-auto px-5 py-7">
    <div class="flex justify-between items-center mb-6">
      <h2 class="text-[22px] font-bold text-ink-900">导入简历</h2>
      <button class="btn-outline inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-[13px] font-semibold border border-warm-200 text-ink-600 cursor-pointer hover:border-brand-600 hover:text-brand-600 transition-colors" @click="$router.back()">
        ← 返回
      </button>
    </div>

    <div class="bg-white rounded-xl border border-warm-200 shadow-sm p-5 mb-6">
      <div class="text-sm font-semibold text-ink-900 mb-4 pb-3.5 border-b border-warm-100">Step 1 — 上传 DOCX 简历文件</div>
      <FileUpload @uploaded="onUploaded" @deleted="onDeleted" />
    </div>

    <div class="text-center py-5">
      <button
        class="btn-primary inline-flex items-center gap-1.5 px-7 py-3 rounded-full text-[15px] font-semibold disabled:opacity-50 disabled:cursor-not-allowed"
        :disabled="!parsedId"
        @click="goToAnalysis"
      >
        开始JD分析
      </button>
      <div class="text-xs text-ink-400 mt-2">
        {{ parsedId ? '解析成功！点击上方按钮开始JD分析' : '请先上传并解析简历文件' }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.btn-primary { background: var(--color-brand-600); color: #fff; transition: all 0.2s; }
.btn-primary:hover:not(:disabled) { background: #6A3E1E; }
</style>
