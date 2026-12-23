<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import EarnedBadges from '@/shared/components/EarnedBadges.vue'
import GameStreak from '@/shared/components/GameStreak.vue'
import ResultCard from '@/shared/components/ResultCard.vue'
import { useGameDay } from '@/shared/composables/useGameDay'

import { useEarnedBadges, useGameStreak } from '../api/queries'
import type { GroupsGame } from '../types'

const props = defineProps<{ game: GroupsGame }>()

const { t } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay())
const streak = useGameStreak()

const result = computed(() => `${props.game.score ?? 0}/${props.game.max_score}`)
const title = computed(() => {
  if (props.game.given_up) return t('common.giveUp.result')
  if (props.game.solved) return t('groups.result.solved')
  return t('groups.result.lost')
})
</script>

<template>
  <section class="groups-result" data-test="result">
    <h2 class="groups-result__title" data-test="result-title">{{ title }}</h2>
    <ResultCard game="groups" :result="result" :duration-ms="game.duration_ms">
      <p class="groups-result__line" data-test="result-found">
        {{ t('groups.result.found', { count: game.found.length }) }}
      </p>
      <p class="groups-result__line" data-test="result-mistakes">
        {{ t('groups.result.mistakes', { count: game.mistakes }, game.mistakes) }}
      </p>
      <p class="groups-result__comeback">{{ t('groups.result.comeback') }}</p>
    </ResultCard>
    <GameStreak :streak="streak" />
    <EarnedBadges :badges="badges()" :signed-out="signedOut()" />
  </section>
</template>

<style scoped>
.groups-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
  width: 100%;
  text-align: center;
}

.groups-result__title {
  margin: 0;
  font-size: 1.25rem;
}

.groups-result__line {
  margin: 0.25rem 0 0;
  font-weight: 600;
}

.groups-result__comeback {
  margin: 0.75rem 0 0;
  color: var(--dz-text-muted);
}
</style>
