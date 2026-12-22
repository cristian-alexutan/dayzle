<!--
  GameStatsTiles: the signed-in player's stats for one game as a row of tiles, on the game's
  landing page. Shows nothing for a guest, while loading, or when the stats can't load.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { useGameStatsQuery } from '../api/queries'
import type { GameKey } from '../types'
import GameStatsList from './GameStatsList.vue'

const props = defineProps<{ game: GameKey }>()

const { t } = useI18n()
const query = useGameStatsQuery()
// Shown only once the stats hold this game (guests get none).
const stats = computed(() => (query.data.value?.[props.game] ? query.data.value : null))
</script>

<template>
  <section v-if="stats" :aria-label="t('stats.yours')">
    <GameStatsList :game="game" :stats="stats" tiles />
  </section>
</template>
