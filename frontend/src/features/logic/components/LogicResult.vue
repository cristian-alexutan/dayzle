<!-- LogicResult: the end-of-game dialog: the score out of 1000, the mistakes and the time.
     In practice, with a button to play again. -->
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
import type { LogicBoardGame } from '../types'

const props = defineProps<{ game: LogicBoardGame; practice?: boolean; starting?: boolean }>()
const emit = defineEmits<{ playAgain: [] }>()
const visible = defineModel<boolean>('visible', { required: true })

const { t } = useI18n()
const { badges, signedOut } = useEarnedBadges(useGameDay(), () => !props.practice)
const streak = useGameStreak(() => !props.practice)

const result = computed(() => `${props.game.score ?? 0}/1000`)
const title = computed(() => t(props.game.given_up ? 'common.giveUp.result' : 'logic.result.title'))
</script>

<template>
  <AppDialog v-model:visible="visible" :header="title" size="result" game="logic">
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
      <AppButton
        v-if="practice"
        :label="t('logic.practice.playAgain')"
        icon="pi pi-refresh"
        :loading="starting"
        data-test="result-play-again"
        @click="emit('playAgain')"
      />
    </ResultCard>
    <GameStreak v-if="!practice" :streak="streak" />
    <EarnedBadges v-if="!practice" :badges="badges()" :signed-out="signedOut()" />
  </AppDialog>
</template>

<style scoped>
.logic-result__mistakes {
  margin: 0;
  color: var(--dz-text-muted);
}
</style>
