<!-- GeoResult: the end of the game: the score out of 5000, the time and every round on a map.
     In practice there's no time, and a button to play again. On a wide screen the summary and
     the rounds sit on the left and a tall map on the right; on a narrow one they stack. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import EarnedBadges from '@/shared/components/EarnedBadges.vue'
import GameStreak from '@/shared/components/GameStreak.vue'
import ResultCard from '@/shared/components/ResultCard.vue'
import { useGameDay } from '@/shared/composables/useGameDay'

import { useDistanceFormat } from '../composables/useDistanceFormat'
import { useEarnedBadges, useGameStreak } from '../api/queries'
import type { GeoBoardGame } from '../types'
import GeoMap from './GeoMap.vue'

const props = defineProps<{ game: GeoBoardGame; practice?: boolean; starting?: boolean }>()
const emit = defineEmits<{ playAgain: [] }>()

const { t } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay(), () => !props.practice)
const streak = useGameStreak(() => !props.practice)
const formatDistance = useDistanceFormat()

const result = computed(() => `${props.game.total_score}/${props.game.max_score}`)
const title = computed(() => {
  if (props.game.given_up) return t('common.giveUp.result')
  if (props.game.solved) return t('geo.result.won')
  return t(props.practice ? 'geo.practice.lost' : 'geo.result.lost')
})
const durationMs = computed(() => ('duration_ms' in props.game ? props.game.duration_ms : null))
</script>

<template>
  <section class="geo-result" data-test="result">
    <div class="geo-result__summary">
      <h2 class="geo-result__title">{{ title }}</h2>
      <ResultCard :game="practice ? undefined : 'geo'" :result="result" :duration-ms="durationMs" />
      <AppButton
        v-if="practice"
        :label="t('geo.practice.playAgain')"
        icon="pi pi-refresh"
        :loading="starting"
        data-test="play-again"
        @click="emit('playAgain')"
      />
      <GameStreak v-if="!practice" :streak="streak" />
      <EarnedBadges v-if="!practice" :badges="badges()" :signed-out="signedOut()" />
    </div>
    <GeoMap
      class="geo-result__map"
      :bounds="game.region.bounds"
      :results="game.results"
      :missed="game.missed_rounds"
      numbered
    />
    <ol class="geo-result__rounds" :aria-label="t('geo.result.rounds')">
      <li v-for="round in game.results" :key="round.round" data-test="result-round">
        <span class="geo-result__round">{{ t('geo.result.round', { round: round.round }) }}</span>
        <span>{{ formatDistance(round.distance_m) }}</span>
        <span class="geo-result__score">
          {{ t('geo.points', { score: round.score }) }}
          <i
            v-if="round.hinted"
            class="pi pi-lightbulb"
            :title="t('geo.hint.used', { points: game.hint_penalty })"
            :aria-label="t('geo.hint.used', { points: game.hint_penalty })"
            data-test="result-hinted"
          />
        </span>
      </li>
      <li
        v-for="round in game.missed_rounds"
        :key="round.round"
        class="geo-result__missed"
        data-test="result-missed"
      >
        <span class="geo-result__round">{{ t('geo.result.round', { round: round.round }) }}</span>
        <span>{{ t('geo.result.missed') }}</span>
        <span class="geo-result__score">{{ t('geo.points', { score: 0 }) }}</span>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.geo-result {
  display: grid;
  grid-template-areas:
    'summary'
    'map'
    'rounds';
  gap: 1.25rem;
  width: 100%;
}

/* Wide: the summary and the rounds in a column on the left, the map filling the right. */
@media (min-width: 56rem) {
  .geo-result {
    grid-template-columns: minmax(0, 22rem) minmax(0, 1fr);
    grid-template-rows: auto 1fr;
    grid-template-areas:
      'summary map'
      'rounds map';
    align-items: start;
  }
}

.geo-result__summary {
  grid-area: summary;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  padding: 1.25rem 1rem 1.5rem;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
}

.geo-result__title {
  margin: 0;
  font-size: 1.25rem;
  text-align: center;
}

.geo-result__map {
  grid-area: map;
  height: 24rem;
}

@media (min-width: 56rem) {
  .geo-result__map {
    height: 100%;
    min-height: 32rem;
  }
}

/* The rounds on a white card, one soft blue row each. */
.geo-result__rounds {
  grid-area: rounds;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  box-sizing: border-box;
  margin: 0;
  padding: 1rem;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
  list-style: none;
}

.geo-result__rounds li {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 0.5rem;
  padding: 0.625rem 0.75rem;
  border-radius: 14px;
  background: var(--dz-game-page, var(--dz-surface-soft));
  font-variant-numeric: tabular-nums;
}

.geo-result__missed {
  color: var(--dz-text-muted);
}

.geo-result__round {
  font-weight: 600;
}

.geo-result__score {
  font-weight: 700;
  text-align: right;
}
</style>
