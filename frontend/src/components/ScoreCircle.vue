<script setup>
import { computed } from 'vue'

const props = defineProps({
  score: { type: Number, default: 0 },
  size: { type: Number, default: 130 },
})

const color = computed(() => {
  if (props.score >= 80) return '#059669'
  if (props.score >= 60) return '#f59e0b'
  return '#dc2626'
})

const radius = computed(() => props.size / 2 - 8)
const circumference = computed(() => radius.value * 2 * Math.PI)
const dashArray = computed(() => (props.score / 100 * circumference.value).toFixed(0))
</script>

<template>
  <div class="inline-flex items-center justify-center flex-shrink-0">
    <svg :width="size" :height="size" :viewBox="`0 0 ${size} ${size}`">
      <circle
        :cx="size / 2"
        :cy="size / 2"
        :r="radius"
        fill="none"
        stroke="#EDE4DA"
        :stroke-width="size / 16"
      />
      <circle
        :cx="size / 2"
        :cy="size / 2"
        :r="radius"
        fill="none"
        :stroke="color"
        :stroke-width="size / 16"
        stroke-linecap="round"
        :stroke-dasharray="`${dashArray} ${circumference}`"
        :transform="`rotate(-90 ${size/2} ${size/2})`"
        style="transition: stroke-dasharray 1s ease"
      />
      <text
        :x="size / 2"
        :y="size / 2 - 5"
        text-anchor="middle"
        class="text-[28px] font-bold"
        fill="currentColor"
      >
        {{ score }}
      </text>
      <text
        :x="size / 2"
        :y="size / 2 + 17"
        text-anchor="middle"
        class="text-[11px]"
        fill="#B8A89E"
      >
        / 100
      </text>
    </svg>
  </div>
</template>
