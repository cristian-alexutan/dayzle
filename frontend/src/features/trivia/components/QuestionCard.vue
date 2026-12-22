<!-- QuestionCard: the current question, its category and its four choices. -->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import type { ChoiceState, Question } from '../types'
import AnswerOption from './AnswerOption.vue'

const LETTERS = ['A', 'B', 'C', 'D', 'E', 'F']

defineProps<{
  question: Question
  /** How each choice is drawn, by choice id. */
  choiceState: (choiceId: number) => ChoiceState
  selected: number | null
  disabled?: boolean
}>()
defineEmits<{ choose: [choiceId: number] }>()

const { t } = useI18n()
</script>

<template>
  <section class="question-card" data-test="question-card">
    <p class="question-card__category" data-test="category">
      {{ t(`trivia.categories.${question.category}`) }}
    </p>
    <div class="question-card__sticker">
      <h2 class="question-card__text" data-test="question-text">{{ question.text }}</h2>
    </div>
    <div class="question-card__choices" role="group" :aria-label="question.text">
      <AnswerOption
        v-for="(choice, index) in question.choices"
        :key="choice.id"
        :text="choice.text"
        :letter="LETTERS[index] ?? String(index + 1)"
        :state="choiceState(choice.id)"
        :selected="selected === choice.id"
        :disabled="disabled || choiceState(choice.id) === 'removed'"
        @select="$emit('choose', choice.id)"
      />
    </div>
  </section>
</template>

<style scoped>
.question-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 1rem;
  width: 100%;
}

.question-card__category {
  margin: 0;
  padding: 0.3rem 0.75rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-outline);
  font-size: 0.875rem;
  font-weight: 600;
}

/* The question is the page's big sticker, in Trivia's pink. */
.question-card__sticker {
  box-sizing: border-box;
  width: 100%;
  padding: 1.75rem 2rem;
  border: 5px solid var(--dz-sticker-edge);
  border-radius: 34px;
  background: var(--dz-game);
  box-shadow:
    0 9px 0 var(--dz-game-shadow),
    var(--dz-shadow-lift);
  color: var(--dz-on-game);
  rotate: -0.6deg;
}

.question-card__text {
  margin: 0;
  font-size: clamp(1.375rem, 4.5vw, 2rem);
  font-weight: 700;
  line-height: 1.2;
}

.question-card__choices {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.875rem;
  width: 100%;
  margin-top: 0.75rem;
}

@media (max-width: 36rem) {
  .question-card__choices {
    grid-template-columns: minmax(0, 1fr);
  }

  .question-card__sticker {
    padding: 1.25rem 1.375rem;
  }
}
</style>
