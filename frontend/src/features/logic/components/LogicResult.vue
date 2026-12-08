<!-- LogicResult: the end-of-game dialog: the score out of 1000, the mistakes and the time. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppDialog from '@/shared/components/AppDialog.vue'
import GameStreak from '@/shared/components/GameStreak.vue'
import ResultCard from '@/shared/components/ResultCard.vue'

import { useStreaksQuery } from '../api/queries'
import type { LogicGame } from '../types'

const props = defineProps<{ game: LogicGame }>()
const visible = defineModel<boolean>('visible', { required: true })

const streaks = useStreaksQuery()
/** This game's streak, now that the game is finished: null for a guest, undefined while loading. */
const streak = computed(() => {
  const data = streaks.data.value
  return data === undefined ? undefined : (data?.games.logic ?? null)
})

const { t } = useI18n()

const result = computed(() => `${props.game.score ?? 0}/1000`)
</script>

<template>
  <AppDialog v-model:visible="visible" :header="t('logic.result.title')" size="result">
    <ResultCard :result="result" :duration-ms="game.duration_ms">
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
      <GameStreak :streak="streak" />
    </ResultCard>
  </AppDialog>
</template>

<style scoped>
.logic-result__mistakes {
  margin: 0;
  color: var(--dz-text-muted);
}
</style>
