<script setup lang="ts">
import { computed, ref } from 'vue'

const today = computed(() => new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric', month: 'long', year: 'numeric', weekday: 'long',
}).format(new Date()))

const moods = [
  { value: 1, emoji: '☹', label: 'Очень плохо' },
  { value: 2, emoji: '◔', label: 'Скорее плохо' },
  { value: 3, emoji: '☺', label: 'Хорошо' },
  { value: 4, emoji: '✦', label: 'Отлично' },
]

const conditions = [
  { value: 1, emoji: '▧', label: 'Очень плохо' },
  { value: 2, emoji: '▥', label: 'Скорее плохо' },
  { value: 3, emoji: '↗', label: 'Хорошо' },
  { value: 4, emoji: '⚡', label: 'Отлично' },
]

const mood = ref<number | null>(null)
const physicalState = ref<number | null>(null)
const comment = ref('')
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

    <section class="entry-card" aria-labelledby="entry-title">
      <div class="section-heading">
        <div>
          <p class="eyebrow">ЕЖЕДНЕВНАЯ ЗАПИСЬ</p>
          <h2 id="entry-title">Состояние на сегодня</h2>
        </div>
        <span class="today-pill">Сегодня</span>
      </div>

      <div class="rating-section">
        <h3>Настроение</h3>
        <div class="rating-grid">
          <button
            v-for="item in moods"
            :key="item.value"
            type="button"
            class="rating-option"
            :class="{ selected: mood === item.value }"
            :aria-pressed="mood === item.value"
            @click="mood = item.value"
          >
            <span class="rating-symbol">{{ item.emoji }}</span>
            <span class="rating-label">{{ item.label }}</span>
          </button>
        </div>
      </div>

      <div class="rating-section">
        <h3>Физическое состояние</h3>
        <div class="rating-grid">
          <button
            v-for="item in conditions"
            :key="item.value"
            type="button"
            class="rating-option"
            :class="{ selected: physicalState === item.value }"
            :aria-pressed="physicalState === item.value"
            @click="physicalState = item.value"
          >
            <span class="rating-symbol">{{ item.emoji }}</span>
            <span class="rating-label">{{ item.label }}</span>
          </button>
        </div>
      </div>

      <div class="comment-section">
        <label for="daily-comment">Комментарий <span>(необязательно)</span></label>
        <textarea
          id="daily-comment"
          v-model="comment"
          rows="3"
          maxlength="3000"
          placeholder="Что хочется отметить сегодня?"
        ></textarea>
        <div class="field-hint">{{ comment.length }} / 3000</div>
      </div>

      <button class="primary-button" type="button" disabled>
        <span aria-hidden="true">✓</span>
        Сохранение подключим следующим этапом
      </button>
      <p class="form-footnote">Выборы пока хранятся только в этой открытой странице.</p>
    </section>

    <div class="below-note">
      <span class="note-sparkle">✧</span>
      <p>Здесь не нужно быть идеальным. Достаточно просто замечать, как ты себя чувствуешь.</p>
    </div>
  </section>
</template>
