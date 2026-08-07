<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()

const links = [
  { to: '/', label: '首页' },
  { to: '/interviews', label: '模拟面试' },
]
</script>

<template>
  <nav class="sticky top-0 z-50 bg-white/85 backdrop-blur-md border-b border-warm-200 h-14 flex items-center justify-between px-7">
    <router-link to="/" class="flex items-center gap-1.5 text-lg font-bold text-ink-900 no-underline">
      <img :src="'/static/img/cat.png'" alt="" class="w-6 h-6 object-contain flex-shrink-0" />
      求职<span class="text-brand-600">喵</span>
    </router-link>
    <div class="flex gap-1">
      <router-link
        v-for="link in links"
        :key="link.to"
        :to="link.to"
        class="px-4 py-1.5 rounded-full text-[13px] font-medium transition-colors no-underline"
        :class="route.path === link.to
          ? 'bg-brand-600 text-white'
          : 'text-ink-600 hover:bg-brand-50 hover:text-brand-600'"
      >
        {{ link.label }}
      </router-link>
    </div>
  </nav>
</template>
