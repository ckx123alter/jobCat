import { ref } from 'vue'

// 全局 Toast 状态
const toasts = ref([])
let nextId = 0

export function useToast() {
  function showToast(message, type = 'info') {
    const id = nextId++
    toasts.value.push({ id, message, type })
    setTimeout(() => {
      toasts.value = toasts.value.filter(t => t.id !== id)
    }, 3000)
  }
  return { toasts, showToast }
}