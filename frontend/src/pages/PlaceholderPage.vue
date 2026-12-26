<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'

const route = useRoute()
const content = computed(() => {
  const sections: Record<string, { title: string; description: string; icon: string }> = {
    reports: { title: 'AI-отчёты', description: 'Здесь можно будет запросить и просматривать отчёты за выбранный период.', icon: 'reports' },
  }
  return sections[route.path.replace(/^\//, '')] ?? sections.reports
})
</script>

<template>
  <section class="placeholder-page">
    <div class="placeholder-icon"><AppIcon :name="content.icon" :size="32" /></div>
    <p class="eyebrow">РАЗДЕЛ ПРИЛОЖЕНИЯ</p>
    <h1>{{ content.title }}</h1>
    <p>{{ content.description }}</p>
    <span class="coming-soon">Будет реализовано в следующих этапах</span>
  </section>
</template>
