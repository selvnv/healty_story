<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const content = computed(() => {
  const sections: Record<string, { title: string; description: string; icon: string }> = {
    history: { title: 'История', description: 'Здесь появится календарь и список ежедневных записей.', icon: '▦' },
    analytics: { title: 'Аналитика', description: 'Здесь будут графики настроения и физического состояния.', icon: '▥' },
    reports: { title: 'AI-отчёты', description: 'Здесь можно будет запросить и просматривать отчёты за выбранный период.', icon: '▤' },
    profile: { title: 'Профиль', description: 'Здесь будут персональные сведения, часовой пояс и история веса.', icon: '◉' },
  }
  return sections[String(route.params.section)] ?? sections.history
})
</script>

<template>
  <section class="placeholder-page">
    <div class="placeholder-icon">{{ content.icon }}</div>
    <p class="eyebrow">РАЗДЕЛ ПРИЛОЖЕНИЯ</p>
    <h1>{{ content.title }}</h1>
    <p>{{ content.description }}</p>
    <span class="coming-soon">Будет реализовано в следующих этапах</span>
  </section>
</template>
