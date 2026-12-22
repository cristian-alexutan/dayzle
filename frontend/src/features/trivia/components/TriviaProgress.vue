<!-- TriviaProgress: "Question 2/5" and one dot per question, colored once it's answered. -->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import type { QuestionOutcome } from '../composables/useQuizProgress'

defineProps<{ current: number; total: number; outcomes: QuestionOutcome[] }>()

const { t } = useI18n()
</script>

<template>
  <div class="trivia-progress">
    <span class="trivia-progress__label" data-test="progress">
      {{ t('trivia.progress', { current, total }) }}
    </span>
    <ol class="trivia-progress__dots" :aria-label="t('trivia.progressDots')">
      <li
        v-for="(outcome, index) in outcomes"
        :key="index"
        class="trivia-progress__dot"
        :class="[
          `trivia-progress__dot--${outcome}`,
          { 'trivia-progress__dot--current': index + 1 === current },
        ]"
        :aria-label="t(`trivia.outcome.${outcome}`, { number: index + 1 })"
        data-test="progress-dot"
      />
    </ol>
  </div>
</template>

<style scoped>
.trivia-progress {
  display: flex;
  flex-direction: column;
  gap: 0.625rem;
  width: 100%;
}

.trivia-progress__label {
  color: var(--dz-text-muted);
  font-size: 0.9375rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.trivia-progress__dots {
  display: flex;
  gap: 0.375rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.trivia-progress__dot {
  flex: 1;
  height: 0.75rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-border);
}

.trivia-progress__dot--current {
  background: var(--dz-game-dot);
  box-shadow: inset 0 0 0 2px var(--dz-game-shadow);
}

.trivia-progress__dot--correct {
  background: var(--dz-correct);
  box-shadow: none;
}

.trivia-progress__dot--wrong {
  background: var(--dz-accent);
  box-shadow: none;
}
</style>
