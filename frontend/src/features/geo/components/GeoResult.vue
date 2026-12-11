<!-- GeoResult: the end of the game: the score out of 5000, the time and every round on a map.
     In practice there's no time, and a button to play again. -->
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
    <GeoMap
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
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
}

.geo-result__title {
  margin: 0;
  font-size: 1.25rem;
}

.geo-result__rounds {
  width: 100%;
  margin: 0;
  padding: 0;
  list-style: none;
}

.geo-result__rounds li {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  padding: 0.4rem 0;
  border-bottom: 1px solid var(--dz-border);
}

.geo-result__missed {
  color: var(--dz-text-muted);
}

.geo-result__round {
  font-weight: 600;
}

.geo-result__score {
  text-align: right;
}
</style>
