<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ name: string; size?: number; label?: string }>()
const path = computed(() => `/icons/${props.name}.png`)
</script>

<template>
  <img
    class="pixel-mood-icon"
    :src="path"
    :width="size ?? 36"
    :height="size ?? 36"
    :style="{ width: `${size ?? 36}px`, height: `${size ?? 36}px` }"
    :alt="label ?? ''"
    :aria-hidden="label ? undefined : 'true'"
    draggable="false"
  />
</template>
