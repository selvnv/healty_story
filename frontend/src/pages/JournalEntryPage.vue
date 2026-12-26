<script setup lang="ts">
import JournalForm from '@/components/journal/JournalForm.vue'
import { RouterLink } from 'vue-router'

const props = defineProps<{ entryDate: string }>()
</script>

<template>
  <section class="journal-date-page">
    <RouterLink class="back-to-history" to="/history">← Вернуться к истории</RouterLink>
    <JournalForm :entry-date="props.entryDate" />
  </section>
</template>
