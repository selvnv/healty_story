<script setup lang="ts">
import { RouterLink } from 'vue-router'
import AppIcon from './AppIcon.vue'

defineProps<{ to: string; label: string }>()
</script>

<template>
  <RouterLink :to="to" class="icon-link dashboard-detail-link" :aria-label="label" :title="label">
    <AppIcon name="arrow-right" :size="20" />
  </RouterLink>
</template>
