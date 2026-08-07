<script setup>
defineProps({
  toasts: { type: Array, default: () => [] },
})

const typeClass = {
  success: 'bg-success-500',
  error: 'bg-danger-500',
  info: 'bg-ink-900',
}
</script>

<template>
  <Teleport to="body">
    <div
      v-for="toast in toasts"
      :key="toast.id"
      class="fixed bottom-6 left-1/2 -translate-x-1/2 px-6 py-3 rounded-full text-white font-semibold text-sm shadow-lg z-[2000] animate-[toastIn_0.3s_ease] max-w-[400px] text-center"
      :class="typeClass[toast.type] || typeClass.info"
    >
      {{ toast.message }}
    </div>
  </Teleport>
</template>
