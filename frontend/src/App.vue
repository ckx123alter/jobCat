<script setup>
import { provide } from 'vue'
import AppNavbar from './components/AppNavbar.vue'
import AppToast from './components/AppToast.vue'
import { useToast } from './composables/useApi'

const { toasts, showToast } = useToast()
provide('toast', showToast)
window.showToast = showToast // 兼容旧代码
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <AppNavbar />
    <main class="flex-1">
      <router-view v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" />
        </Transition>
      </router-view>
    </main>
    <AppToast :toasts="toasts" />
  </div>
</template>
