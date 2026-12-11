<!-- MathResult: the end-of-game dialog: score, how close, steps, difficulty, time, a solution. -->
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
import { MAX_SCORE, type MathBoardGame } from '../types'
import StepList from './StepList.vue'

const props = defineProps<{ game: MathBoardGame; practice?: boolean }>()
const visible = defineModel<boolean>('visible', { required: true })
const emit = defineEmits<{ playAgain: [] }>()

const { t } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay(), () => !props.practice)
const streak = useGameStreak(() => !props.practice)

const title = computed(() => {
  const { given_up, solved, target, final_result, distance } = props.game
  if (given_up) return t('common.giveUp.result')
  if (solved) return t('math.result.exact', { target })
  return t('math.result.close', { result: final_result, distance, target })
})
const durationMs = computed(() => ('duration_ms' in props.game ? props.game.duration_ms : null))
const operations = computed(() => props.game.operations ?? props.game.steps.length)
</script>

<template>
  <AppDialog v-model:visible="visible" :header="title" size="result">
    <ResultCard
      :game="practice ? undefined : 'math'"
      :result="String(game.score ?? 0)"
      :duration-ms="durationMs"
    >
      <p class="math-result__out-of" data-test="score-out-of">
        {{ t('math.result.outOf', { max: MAX_SCORE }) }}
      </p>
      <dl class="math-result__details">
        <div>
          <dt>{{ t('math.result.stepsLabel') }}</dt>
          <dd data-test="result-steps">
            {{ t('math.result.steps', { count: operations, min: game.min_operations }) }}
          </dd>
        </div>
        <div v-if="game.hints">
          <dt>{{ t('math.result.hintsLabel') }}</dt>
          <dd data-test="result-hints">
            {{
              t(
                'math.result.hints',
                { count: game.hints, points: game.hints * game.hint_penalty },
                game.hints,
              )
            }}
          </dd>
        </div>
        <div v-if="game.difficulty">
          <dt>{{ t('math.result.difficultyLabel') }}</dt>
          <dd data-test="result-difficulty">
            {{ t(`math.result.difficulty.${game.difficulty}`) }}
          </dd>
        </div>
      </dl>
      <section v-if="game.solution?.length" class="math-result__solution" data-test="solution">
        <h3 class="math-result__heading">{{ t('math.result.solution') }}</h3>
        <StepList :steps="game.solution" />
      </section>
      <AppButton
        v-if="practice"
        class="math-result__play-again"
        :label="t('math.practice.playAgain')"
        icon="pi pi-sync"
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
.math-result__play-again {
  margin-top: 1rem;
}

.math-result__out-of {
  margin: 0 0 1rem;
  color: var(--dz-text-muted);
}

.math-result__details {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  margin: 0 0 1rem;
}

.math-result__details dt {
  color: var(--dz-text-muted);
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.math-result__details dd {
  margin: 0.2rem 0 0;
  font-weight: 700;
}

.math-result__solution {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  text-align: left;
}

.math-result__heading {
  margin: 0;
  font-size: 1rem;
  font-weight: 800;
}
</style>
