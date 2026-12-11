<!-- WordResult: the end-of-game dialog: 3/6 or X/6, the word in tiles, and the time. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppDialog from '@/shared/components/AppDialog.vue'
import EarnedBadges from '@/shared/components/EarnedBadges.vue'
import GameStreak from '@/shared/components/GameStreak.vue'
import ResultCard from '@/shared/components/ResultCard.vue'
import { useGameDay } from '@/shared/composables/useGameDay'

import { useEarnedBadges, useGameStreak } from '../api/queries'
import type { WordBoardGame } from '../types'
import WordTile from './WordTile.vue'

const props = defineProps<{ game: WordBoardGame; practice?: boolean }>()
const visible = defineModel<boolean>('visible', { required: true })
const emit = defineEmits<{ playAgain: [] }>()

const { t } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay(), () => !props.practice)
const streak = useGameStreak(() => !props.practice)

// The guesses it took, Wordle-style: 3 guesses is 3/6. Each hint counts as `hint_penalty`
// extra guesses (the points it costs), up to 6: 3 guesses and 1 hint is 5/6. A failed game is X/6.
const result = computed(() => {
  const { solved, guesses, hints, hint_penalty, max_attempts } = props.game
  const attempts = Math.min(guesses.length + hints.length * hint_penalty, max_attempts)
  return `${solved ? attempts : 'X'}/${max_attempts}`
})
const title = computed(() => {
  if (props.game.given_up) return t('common.giveUp.result')
  if (props.game.solved) return t('word.result.won')
  return t(props.practice ? 'word.practice.lost' : 'word.result.lost')
})
const durationMs = computed(() => ('duration_ms' in props.game ? props.game.duration_ms : null))
const answerLetters = computed(() => Array.from(props.game.answer ?? ''))
const hintsUsed = computed(() => props.game.hints.length)
const summary = computed(() => {
  const guesses = t('word.result.guesses', props.game.guesses.length)
  return hintsUsed.value > 0 ? `${guesses} · ${t('word.result.hints', hintsUsed.value)}` : guesses
})
</script>

<template>
  <AppDialog v-model:visible="visible" :header="title" size="result">
    <ResultCard :game="practice ? undefined : 'word'" :result="result" :duration-ms="durationMs">
      <p class="word-result__summary" data-test="summary">{{ summary }}</p>
      <p class="word-result__label">{{ t('word.result.answer') }}</p>
      <div class="word-result__tiles" :aria-label="game.answer ?? undefined" data-test="answer">
        <WordTile
          v-for="(letter, index) in answerLetters"
          :key="index"
          :letter="letter"
          :color="game.solved ? 'correct' : 'accent'"
          aria-hidden="true"
          data-test="answer-tile"
        />
      </div>
      <AppButton
        v-if="practice"
        class="word-result__play-again"
        :label="t('word.practice.playAgain')"
        icon="pi pi-refresh"
        rounded
        data-test="result-play-again"
        @click="emit('playAgain')"
      />
    </ResultCard>
    <GameStreak v-if="!practice" :streak="streak" />
    <EarnedBadges v-if="!practice" :badges="badges()" :signed-out="signedOut()" />
  </AppDialog>
</template>

<style scoped>
.word-result__label {
  margin: 0 0 0.5rem;
  color: var(--dz-text-muted);
}

.word-result__summary {
  margin: 0 0 0.75rem;
  color: var(--dz-text-muted);
}

.word-result__play-again {
  margin-top: 1.25rem;
}

.word-result__tiles {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  gap: 0.35rem;
  width: min(100%, 15rem);
  margin: 0 auto;
}
</style>
