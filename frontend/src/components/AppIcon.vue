<script setup lang="ts">
withDefaults(defineProps<{ name: string; size?: number }>(), { size: 20 })

const symbols: Record<string, string> = {
  home: '⌂',
  history: '▦',
  analytics: '▥',
  reports: '▤',
  profile: '◉',
  settings: '⚙',
  logout: '↗',
}
</script>

<template>
  <span class="app-icon" :style="{ width: `${size}px`, height: `${size}px` }" aria-hidden="true">
    {{ symbols[name] ?? '◇' }}
  </span>
</template>
