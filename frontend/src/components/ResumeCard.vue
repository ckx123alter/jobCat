<script setup>
import { ref, computed, inject } from 'vue'
import ResumePreview from './ResumePreview.vue'

const toast = inject('toast')
const emit = defineEmits(['deleted'])
const props = defineProps({
  resume: { type: Object, required: true },
})

const showPreview = ref(false)

const displayName = computed(() => {
  const fn = props.resume.source_filename || ''
  if (fn) return fn.replace(/\.docx$/i, '')
  return props.resume.name || '未命名'
})

async function doDelete(id) {
  if (!confirm('确定要删除这份简历吗？此操作不可撤销。')) return
  try {
    const r = await fetch(`/api/resume/${id}`, { method: 'DELETE' })
    if (!r.ok) throw new Error('删除失败')
    toast?.('简历已删除', 'success')
    emit('deleted', id)
  } catch (e) {
    toast?.('删除失败：' + e.message, 'error')
  }
}
</script>

<template>
  <div
    class="card bg-white rounded-xl border border-warm-200 shadow-sm hover:shadow-md transition-all cursor-pointer border-l-[3px] border-l-brand-600 overflow-hidden"
    @click="$router.push(`/resume/${resume.id}/jd`)"
  >
    <div class="p-[18px]">
      <div class="flex items-center gap-2.5 mb-2.5">
        <img
          v-if="resume.photo_path"
          :src="resume.photo_path"
          class="w-10 h-12 object-cover rounded-md flex-shrink-0"
        />
        <div
          v-else
          class="w-10 h-12 bg-brand-50 rounded-md flex items-center justify-center text-xs font-bold text-brand-600 flex-shrink-0"
        >
          CV
        </div>
        <div class="min-w-0">
          <div class="font-bold text-sm truncate">{{ displayName }}</div>
          <div class="text-[11px] text-ink-400 truncate">{{ resume.email }}</div>
        </div>
      </div>
      <div class="flex gap-1.5 flex-wrap mb-2.5">
        <span v-if="resume.experience?.length" class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold bg-brand-50 text-brand-600">{{ resume.experience.length }} 段经历</span>
        <span v-if="resume.skills?.length" class="inline-block px-2.5 py-0.5 rounded-xl text-[11px] font-semibold bg-success-50 text-success-500">{{ resume.skills.length }} 项技能</span>
      </div>
      <div class="flex gap-1.5">
        <button class="bg-brand-600 hover:bg-brand-700 text-white text-xs py-1.5 px-3 rounded-full font-semibold cursor-pointer border-none transition-colors" @click.stop="$router.push(`/resume/${resume.id}/jd`)">
          JD分析
        </button>
        <button class="btn-outline border border-warm-200 text-ink-600 text-xs py-1.5 px-3 rounded-full font-semibold cursor-pointer hover:border-brand-600 hover:text-brand-600 transition-colors" @click.stop="showPreview = true">
          预览
        </button>
        <button class="bg-danger-500 hover:bg-danger-600 text-white text-xs py-1.5 px-3 rounded-full font-semibold cursor-pointer border-none transition-colors" @click.stop="doDelete(resume.id)">
          删除
        </button>
      </div>
    </div>
  </div>

  <ResumePreview :resume="resume" :show="showPreview" @close="showPreview = false" />
</template>
