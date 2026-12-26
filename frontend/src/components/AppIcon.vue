<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ name: string; size?: number; label?: string }>(), { size: 20 })

const available = new Set([
  'home', 'history', 'analytics', 'reports', 'profile', 'settings', 'logout',
  'calendar', 'weight', 'heart', 'download', 'sparkle', 'shield', 'edit',
  'brand-leaf', 'clipboard', 'dumbbell', 'save',
  'comment', 'check', 'arrow-right', 'arrow-left', 'chevron-left', 'chevron-right', 'trash', 'plant', 'brain', 'robot', 'lock',
  'mood-1', 'mood-2', 'mood-3', 'mood-4',
  'physical-1', 'physical-2', 'physical-3', 'physical-4',
])
const iconPath = computed(() => `/icons/${available.has(props.name) ? props.name : 'heart'}.png`)
</script>

<template>
  <img
    class="app-icon"
    :src="iconPath"
    :width="size"
    :height="size"
    :style="{ width: `${size}px`, height: `${size}px` }"
    :alt="label ?? ''"
    :aria-hidden="label ? undefined : 'true'"
    draggable="false"
  />
</template>
