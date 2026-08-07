import { ref } from 'vue'

/**
 * 打招呼话术生成 — 供 JdAnalysisView 步骤2 和 GreetingModal 共用
 */
export function useGreeting() {
  const greetingLoading = ref(false)
  const greetingData = ref(null)

  async function generateGreeting(resumeId, jdContent, options = {}) {
    if (!jdContent?.trim()) {
      throw new Error('请先输入JD内容')
    }
    greetingLoading.value = true
    greetingData.value = null
    try {
      const form = new FormData()
      form.append('resume_id', resumeId)
      form.append('jd_content', jdContent)
      if (options.companyName) {
        form.append('company_name', options.companyName)
      }

      const resp = await fetch('/api/jd/greeting', { method: 'POST', body: form })
      if (!resp.ok) {
        const e = await resp.json()
        throw new Error(e.detail || '生成失败')
      }
      greetingData.value = await resp.json()
      return greetingData.value
    } finally {
      greetingLoading.value = false
    }
  }

  function resetGreeting() {
    greetingData.value = null
    greetingLoading.value = false
  }

  return {
    greetingLoading,
    greetingData,
    generateGreeting,
    resetGreeting,
  }
}
