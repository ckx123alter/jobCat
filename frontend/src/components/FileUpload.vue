<script setup>
import { ref, inject } from 'vue'
import ResumePreview from './ResumePreview.vue'

const emit = defineEmits(['uploaded', 'deleted'])
const toast = inject('toast')

const dragging = ref(false)
const uploading = ref(false)
const error = ref('')
const fileInput = ref(null)
const uploadedData = ref(null)
const uploadedFileName = ref('')
const showPreview = ref(false)

function trigger() {
  fileInput.value?.click()
}

function remove() {
  uploadedData.value = null
  uploadedFileName.value = ''
  emit('deleted')
}

async function handleFile(file) {
  if (!file.name.endsWith('.docx')) {
    toast?.('请上传 .docx 格式的文件', 'error')
    return
  }
  uploadedFileName.value = file.name
  uploading.value = true
  error.value = ''
  try {
    const form = new FormData()
    form.append('file', file)
    const resp = await fetch('/api/resume/import', { method: 'POST', body: form })
    if (!resp.ok) { const e = await resp.json(); throw new Error(e.detail) }
    const data = await resp.json()
    uploadedData.value = data
    toast?.(`解析成功！${data.name || '姓名'} | ${data.education?.length || 0}段教育 | ${data.experience?.length || 0}段经历`, 'success')
    emit('uploaded', data)
  } catch (e) {
    error.value = e.message
    uploadedFileName.value = ''
    toast?.('解析失败：' + e.message, 'error')
  } finally {
    uploading.value = false
  }
}
</script>

<template>
  <div>
    <!-- 上传中 -->
    <div v-if="uploading" class="border-2 border-dashed border-warm-200 rounded-2xl p-10 text-center">
      <div class="w-6 h-6 border-[2.5px] border-warm-200 border-t-brand-600 rounded-full animate-spin mx-auto mb-3"></div>
      <div class="font-semibold">正在解析简历...</div>
    </div>

    <!-- 已上传：文件卡片 -->
    <div v-else-if="uploadedData" class="bg-warm-50 border border-warm-200 rounded-xl p-4 flex items-center justify-between gap-4 flex-wrap">
      <div class="flex items-center gap-3 min-w-0">
        <div class="text-2xl">📄</div>
        <div class="min-w-0">
          <div class="font-semibold text-sm truncate">{{ uploadedFileName.replace(/\.docx$/i, '') }}</div>
          <div class="text-[11px] text-ink-400">{{ uploadedData.name || '未识别姓名' }} · {{ uploadedData.experience?.length || 0 }}段经历</div>
        </div>
      </div>
      <div class="flex items-center gap-2 flex-shrink-0">
        <button class="btn-outline text-xs py-1.5 px-3 rounded-full" @click="showPreview = true">预览</button>
        <button class="border border-danger-500 text-danger-500 text-xs py-1.5 px-3 rounded-full hover:bg-danger-50 transition-colors cursor-pointer" @click="remove">删除</button>
      </div>
    </div>

    <!-- 未上传：上传区域 -->
    <div
      v-else
      class="border-2 border-dashed border-warm-200 rounded-2xl p-10 text-center cursor-pointer transition-all"
      :class="{
        'border-brand-600 bg-brand-50': dragging,
        'hover:border-brand-600 hover:bg-brand-50': true,
      }"
      @click="trigger"
      @dragover.prevent="dragging = true"
      @dragleave="dragging = false"
      @drop.prevent="dragging = false; handleFile($event.dataTransfer.files[0])"
    >
      <div class="text-[40px] mb-2.5">📄</div>
      <div class="font-semibold text-[15px] mb-1.5">点击上传或拖拽 .docx 文件到此处</div>
      <input ref="fileInput" type="file" accept=".docx" class="hidden" @change="handleFile($event.target.files[0])">
    </div>

    <div v-if="error" class="text-danger-500 text-center pt-4">{{ error }}</div>

    <ResumePreview v-if="uploadedData" :resume="uploadedData" :show="showPreview" @close="showPreview = false" />
  </div>
</template>

<style scoped>
.btn-outline { background: transparent; border: 1.5px solid var(--color-warm-200); color: var(--color-ink-600); border-radius: 9999px; cursor: pointer; transition: all 0.2s; }
.btn-outline:hover { border-color: var(--color-brand-600); color: var(--color-brand-600); }
</style>
