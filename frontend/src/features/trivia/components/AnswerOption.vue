<!-- AnswerOption: one choice of a question; after the answer it shows right, wrong or neither. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { ChoiceState } from '../types'

const props = defineProps<{
  text: string
  letter: string
  state: ChoiceState
  selected?: boolean
  disabled?: boolean
}>()
defineEmits<{ select: [] }>()

const { t } = useI18n()

const stateLabel = computed(() => {
  if (props.state === 'correct') return t('trivia.option.correct')
  if (props.state === 'wrong') return t('trivia.option.wrong')
  if (props.state === 'removed') return t('trivia.option.removed')
  return null
})
const icon = computed(() => {
  if (props.state === 'correct') return 'pi pi-check'
  if (props.state === 'wrong') return 'pi pi-times'
  return null
})
</script>

<template>
  <button
    type="button"
    class="answer-option"
    :class="[`answer-option--${state}`, { 'answer-option--selected': selected }]"
    :disabled="disabled"
    :aria-pressed="selected ? 'true' : 'false'"
    data-test="answer-option"
    @click="$emit('select')"
  >
    <span class="answer-option__letter" aria-hidden="true">{{ letter }}</span>
    <span class="answer-option__text">{{ text }}</span>
    <i v-if="icon" :class="icon" class="answer-option__icon" aria-hidden="true" />
    <span v-if="stateLabel" class="answer-option__sr">{{ stateLabel }}</span>
  </button>
</template>

<style scoped>
.answer-option {
  --option-background: var(--dz-surface);
  --option-color: var(--dz-text);
  --option-border: var(--dz-border);
  --option-shadow: var(--dz-border);
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.875rem;
  width: 100%;
  min-height: 4.25rem;
  box-sizing: border-box;
  padding: 0.75rem 1rem;
  border: 4px solid var(--option-border);
  border-radius: 22px;
  background: var(--option-background);
  box-shadow: 0 5px 0 var(--option-shadow);
  color: var(--option-color);
  font: inherit;
  font-size: 1.1875rem;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  transition:
    transform 0.15s,
    box-shadow 0.15s,
    opacity 0.15s;
}

.answer-option:hover:not(:disabled) {
  --option-border: var(--dz-game-dot);
  --option-shadow: var(--dz-game-dot);
  transform: translateY(-2px);
}

.answer-option:active:not(:disabled) {
  box-shadow: 0 0 0 var(--option-shadow);
  transform: translateY(5px);
}

.answer-option:focus-visible {
  outline: 3px solid var(--dz-link);
  outline-offset: 2px;
}

.answer-option:disabled {
  cursor: default;
}

.answer-option--selected {
  --option-border: var(--dz-ink);
}

.answer-option__letter {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 2.375rem;
  height: 2.375rem;
  border-radius: 12px;
  background: var(--dz-game-page, var(--dz-surface-soft));
  font-size: 1rem;
  font-weight: 700;
}

.answer-option__text {
  flex: 1;
}

.answer-option__icon {
  font-size: 1.25rem;
  font-weight: 700;
}

.answer-option--correct {
  --option-background: var(--dz-correct);
  --option-color: var(--dz-on-correct);
  --option-border: var(--dz-sticker-edge);
  --option-shadow: var(--dz-correct-shadow);
  rotate: -1deg;
}

.answer-option--wrong {
  --option-background: var(--dz-accent);
  --option-color: var(--dz-on-accent);
  --option-border: var(--dz-sticker-edge);
  --option-shadow: var(--dz-game-trivia-shadow);
  rotate: 1deg;
}

.answer-option--correct .answer-option__letter,
.answer-option--wrong .answer-option__letter {
  background: var(--dz-sticker-glass);
}

.answer-option--dimmed {
  opacity: 0.55;
}

/* Taken away by a hint: crossed out and faded, and it can't be picked. */
.answer-option--removed {
  opacity: 0.4;
}

.answer-option--removed .answer-option__text {
  text-decoration: line-through;
}

/* Read by screen readers only: the color and icon say the same to sighted players. */
.answer-option__sr {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

@media (prefers-reduced-motion: reduce) {
  .answer-option {
    transition: none;
  }
}
</style>
