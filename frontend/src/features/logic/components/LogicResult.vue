<!-- LogicResult: the end-of-game dialog: the score out of 1000, the mistakes and the time. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppDialog from '@/shared/components/AppDialog.vue'
import EarnedBadges from '@/shared/components/EarnedBadges.vue'
import ResultCard from '@/shared/components/ResultCard.vue'
import { useGameDay } from '@/shared/composables/useGameDay'

import { useEarnedBadges } from '../api/queries'
import type { LogicGame } from '../types'

const props = defineProps<{ game: LogicGame }>()
const visible = defineModel<boolean>('visible', { required: true })

const { t } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay())

const result = computed(() => `${props.game.score ?? 0}/1000`)
const title = computed(() => t(props.game.given_up ? 'common.giveUp.result' : 'logic.result.title'))
</script>

<template>
  <AppDialog v-model:visible="visible" :header="title" size="result">
    <ResultCard game="logic" :result="result" :duration-ms="game.duration_ms">
      <p class="logic-result__mistakes" data-test="result-mistakes">
        {{ t('logic.result.mistakes', { count: game.mistakes }, game.mistakes) }}
      </p>
      <p v-if="game.hints.length" class="logic-result__mistakes" data-test="result-hints">
        {{
          t(
            'logic.result.hints',
            { count: game.hints.length, points: game.hints.length * game.hint_penalty },
            game.hints.length,
          )
        }}
      </p>
    </ResultCard>
    <EarnedBadges :badges="badges()" :signed-out="signedOut()" />
  </AppDialog>
</template>

<style scoped>
.logic-result__mistakes {
  margin: 0;
  color: var(--dz-text-muted);
}
</style>
