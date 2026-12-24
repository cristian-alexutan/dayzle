<!--
  GuessForm: the text field for the next guess and its button. The field stays focused and keeps
  its text while a guess is sent, so a refused word can be corrected.
-->
<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'

const props = defineProps<{ busy?: boolean; shake?: boolean }>()
const text = defineModel<string>({ required: true })
const emit = defineEmits<{ guess: [] }>()

const { t } = useI18n()
/** The backend's longest word (`MAX_WORD_LENGTH` in its `rules.py`). */
const MAX_LENGTH = 32

const field = ref<HTMLInputElement | null>(null)

function submit() {
  if (!props.busy && text.value.trim()) emit('guess')
}

// Ready to type on a computer; on a phone this would open the keyboard over the board.
onMounted(() => {
  if (window.matchMedia?.('(pointer: fine)').matches) field.value?.focus()
})

// The button takes the focus when it is clicked: give it back for the next word.
watch(
  () => props.busy,
  (busy) => {
    if (!busy) field.value?.focus()
  },
)
</script>

<template>
  <form class="guess-form" :class="{ 'guess-form--shake': shake }" @submit.prevent="submit">
    <input
      ref="field"
      v-model="text"
      class="guess-form__field"
      type="text"
      lang="ro"
      :maxlength="MAX_LENGTH"
      :readonly="busy"
      :aria-label="t('between.guess.field')"
      :placeholder="t('between.guess.placeholder')"
      autocapitalize="none"
      autocomplete="off"
      autocorrect="off"
      spellcheck="false"
      enterkeyhint="send"
      data-test="guess-field"
    />
    <AppButton
      type="submit"
      :label="t('between.guess.send')"
      :loading="busy"
      :disabled="!text.trim()"
      data-test="guess-send"
    />
  </form>
</template>

<style scoped>
.guess-form {
  display: flex;
  gap: 0.5rem;
}

.guess-form__field {
  flex: 1;
  min-width: 0;
  box-sizing: border-box;
  height: 3.25rem;
  padding: 0 1rem;
  border: 3px solid var(--dz-game-strong);
  border-radius: 16px;
  background: var(--dz-surface);
  color: var(--dz-text);
  font: inherit;
  font-size: 1.25rem;
  font-weight: 700;
}

.guess-form__field::placeholder {
  color: var(--dz-text-muted);
  font-weight: 500;
}

.guess-form__field:focus-visible {
  outline: 3px solid var(--dz-game);
  outline-offset: 2px;
}

.guess-form--shake {
  animation: guess-shake 0.4s;
}

@keyframes guess-shake {
  25% {
    transform: translateX(-6px);
  }
  75% {
    transform: translateX(6px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .guess-form--shake {
    animation: none;
  }
}
</style>
