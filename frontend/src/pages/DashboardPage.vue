<script setup lang="ts">
import { computed, ref } from 'vue'
import JournalForm from '@/components/journal/JournalForm.vue'

const todayDate = ref('')
const today = computed(() => {
  if (!todayDate.value) return ''
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric', weekday: 'long',
  }).format(new Date(`${todayDate.value}T12:00:00`))
})
</script>

<template>
  <section class="dashboard">
    <div class="welcome-panel">
      <div class="welcome-copy">
        <p class="eyebrow">ТВОЁ ПРОСТРАНСТВО ЗАБОТЫ О СЕБЕ</p>
        <h1>Привет!</h1>
        <p class="welcome-subtitle">Как ты себя чувствуешь сегодня?</p>
        <p class="today-date">{{ today }}</p>
      </div>
      <div class="pixel-scene" aria-hidden="true">
        <div class="pixel-sun"></div>
        <div class="pixel-tower tower-one"></div>
        <div class="pixel-tower tower-two"></div>
        <div class="pixel-plant">✦</div>
        <div class="pixel-horizon"></div>
      </div>
    </div>

    <JournalForm @loaded="todayDate = $event" />

    <div class="below-note">
      <span class="note-sparkle">✧</span>
      <p>Здесь не нужно быть идеальным. Достаточно просто замечать, как ты себя чувствуешь.</p>
    </div>
  </section>
</template>
