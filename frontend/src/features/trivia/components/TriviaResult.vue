<!-- TriviaResult: the end-of-quiz card: the score out of 5, each question's outcome, the time. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import EarnedBadges from '@/shared/components/EarnedBadges.vue'
import GameStreak from '@/shared/components/GameStreak.vue'
import ResultCard from '@/shared/components/ResultCard.vue'
import { useGameDay } from '@/shared/composables/useGameDay'

import { useEarnedBadges, useGameStreak } from '../api/queries'
import type { TriviaBoardGame } from '../types'

const props = defineProps<{ game: TriviaBoardGame; practice?: boolean; starting?: boolean }>()
const emit = defineEmits<{ playAgain: [] }>()

const { t, locale } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay(), () => !props.practice)
const streak = useGameStreak(() => !props.practice)

const score = computed(() => props.game.score ?? 0)
// Half points are shown the local way: 3,5/5 in Romanian, 3.5/5 in English.
const result = computed(() => {
  const points = new Intl.NumberFormat(locale.value).format(score.value)
  return `${points}/${props.game.max_score}`
})
const durationMs = computed(() => ('duration_ms' in props.game ? props.game.duration_ms : null))
const hintsUsed = computed(() => props.game.hints.length)
const title = computed(() => {
  if (props.game.given_up) return t('common.giveUp.result')
  if (props.game.solved) return t('trivia.result.perfect')
  if (score.value === 0) return t('trivia.result.none')
  return t('trivia.result.done')
})

type Outcome = 'correct' | 'wrong' | 'unanswered'
const OUTCOME_ICONS: Record<Outcome, string> = {
  correct: 'pi pi-check',
  wrong: 'pi pi-times',
  unanswered: 'pi pi-minus',
}

// A question left without an answer (the player gave up) takes its correct choice from
// `solution`, which the quiz sends once it ends.
const rows = computed(() =>
  props.game.questions.map((question) => {
    const answer = props.game.answers.find((given) => given.question === question.id)
    const correctChoice =
      answer?.correct_choice ??
      props.game.solution?.find((row) => row.question === question.id)?.correct_choice
    const correct = question.choices.find((choice) => choice.id === correctChoice)
    const outcome: Outcome = !answer ? 'unanswered' : answer.is_correct ? 'correct' : 'wrong'
    return {
      id: question.id,
      text: question.text,
      correctText: correct?.text ?? '',
      outcome,
      hinted: answer?.hinted === true,
    }
  }),
)
</script>

<template>
  <section class="trivia-result" data-test="result">
    <h2 class="trivia-result__title" data-test="result-title">{{ title }}</h2>
    <ResultCard :game="practice ? undefined : 'trivia'" :result="result" :duration-ms="durationMs">
      <ol class="trivia-result__list">
        <li
          v-for="row in rows"
          :key="row.id"
          class="trivia-result__row"
          :class="`trivia-result__row--${row.outcome}`"
          :aria-label="t(`trivia.option.${row.outcome}`)"
          data-test="result-row"
        >
          <i :class="OUTCOME_ICONS[row.outcome]" aria-hidden="true" />
          <span class="trivia-result__question">
            {{ row.text }}
            <span class="trivia-result__answer">
              {{ row.correctText }}
              <span v-if="row.hinted" class="trivia-result__hinted" data-test="result-hinted">
                · <i class="pi pi-lightbulb" aria-hidden="true" />
                {{ t('trivia.result.hinted') }}
              </span>
            </span>
          </span>
        </li>
      </ol>
      <p v-if="hintsUsed" class="trivia-result__hints" data-test="result-hints">
        {{ t('trivia.result.hints', { count: hintsUsed }, hintsUsed) }}
      </p>
      <AppButton
        v-if="practice"
        class="trivia-result__play-again"
        :label="t('trivia.practice.playAgain')"
        icon="pi pi-sync"
        :loading="starting"
        data-test="play-again"
        @click="emit('playAgain')"
      />
      <p v-else class="trivia-result__comeback">{{ t('trivia.result.comeback') }}</p>
    </ResultCard>
    <GameStreak v-if="!practice" :streak="streak" />
    <EarnedBadges v-if="!practice" :badges="badges()" :signed-out="signedOut()" />
  </section>
</template>

<style scoped>
.trivia-result {
  width: 100%;
  text-align: center;
}

.trivia-result__title {
  margin: 0;
  font-size: 1.25rem;
}

.trivia-result__list {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  margin: 0.5rem 0 0;
  padding: 0;
  list-style: none;
  text-align: left;
}

.trivia-result__row {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  padding: 0.625rem 0.75rem;
  border-radius: 14px;
  background: var(--dz-game-page, var(--dz-surface-soft));
  font-weight: 600;
}

.trivia-result__row .pi {
  margin-top: 0.2rem;
}

.trivia-result__row--correct .pi {
  color: var(--dz-primary-strong);
}

.trivia-result__row--wrong .pi {
  color: var(--dz-accent-strong);
}

.trivia-result__row--unanswered .pi {
  color: var(--dz-text-muted);
}

.trivia-result__question {
  display: flex;
  flex-direction: column;
}

.trivia-result__answer {
  color: var(--dz-text-muted);
  font-size: 0.9rem;
  font-weight: 500;
}

.trivia-result__hinted .pi {
  margin: 0;
  color: var(--dz-text-muted);
}

.trivia-result__hints {
  margin: 0.75rem 0 0;
  color: var(--dz-text-muted);
}

.trivia-result__comeback {
  margin: 1rem 0 0;
  color: var(--dz-text-muted);
}

.trivia-result__play-again {
  margin-top: 1rem;
}
</style>
