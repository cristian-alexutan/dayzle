<!-- BetweenResult: the end-of-game dialog: 3/10 or X/10, the secret word, and the time. -->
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
import type { BetweenBoardGame } from '../types'

const props = defineProps<{ game: BetweenBoardGame; practice?: boolean }>()
const visible = defineModel<boolean>('visible', { required: true })
const emit = defineEmits<{ playAgain: [] }>()

const { t } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay(), () => !props.practice)
const streak = useGameStreak(() => !props.practice)

// As in Cuvântăl, each hint counts as `hint_penalty` extra guesses (the points it costs), up to
// the limit: 3 guesses and 1 hint is 5/10. A failed game is X/10.
const result = computed(() => {
  const { solved, guesses, hints_used, hint_penalty, max_attempts } = props.game
  const attempts = Math.min(guesses.length + hints_used * hint_penalty, max_attempts)
  return `${solved ? attempts : 'X'}/${max_attempts}`
})
const title = computed(() => {
  if (props.game.given_up) return t('common.giveUp.result')
  if (props.game.solved) return t('between.result.won')
  return t(props.practice ? 'between.practice.lost' : 'between.result.lost')
})
const durationMs = computed(() => ('duration_ms' in props.game ? props.game.duration_ms : null))
const summary = computed(() => {
  const guesses = t('between.result.guesses', props.game.guesses.length)
  const hints = props.game.hints_used
  return hints > 0 ? `${guesses} · ${t('between.result.hints', hints)}` : guesses
})
</script>

<template>
  <AppDialog v-model:visible="visible" :header="title" size="result" game="between">
    <ResultCard :game="practice ? undefined : 'between'" :result="result" :duration-ms="durationMs">
      <p class="between-result__text" data-test="summary">{{ summary }}</p>
      <p class="between-result__text">{{ t('between.result.answer') }}</p>
      <p class="between-result__answer" data-test="answer">{{ game.answer }}</p>
      <AppButton
        v-if="practice"
        class="between-result__play-again"
        :label="t('between.practice.playAgain')"
        icon="pi pi-refresh"
        data-test="result-play-again"
        @click="emit('playAgain')"
      />
    </ResultCard>
    <GameStreak v-if="!practice" :streak="streak" />
    <EarnedBadges v-if="!practice" :badges="badges()" :signed-out="signedOut()" />
  </AppDialog>
</template>

<style scoped>
.between-result__text {
  margin: 0 0 0.5rem;
  color: var(--dz-text-muted);
}

.between-result__answer {
  margin: 0 0 0.75rem;
  overflow-wrap: anywhere;
  color: var(--dz-game-strong);
  font-size: 1.75rem;
  font-weight: 700;
}

.between-result__play-again {
  margin-top: 0.5rem;
}
</style>
