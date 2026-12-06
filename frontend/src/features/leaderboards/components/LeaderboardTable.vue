<!-- LeaderboardTable: the ranked players of a game, with the viewer's row highlighted. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { formatDuration } from '@/shared/utils/formatDuration'

import type { GameKey, Leaderboard, LeaderboardRow } from '../types'

const props = defineProps<{ game: GameKey; board: Leaderboard }>()

const { t, locale } = useI18n()

/** The viewer's row is shown under the top, after a gap, when it isn't in it. */
const meBelow = computed(() => {
  const me = props.board.me
  return me && !props.board.entries.some((row) => row.is_me) ? me : null
})

/** What the game ranks by, as the player reads it: guesses, time or points. */
function resultText(row: LeaderboardRow): string {
  if (props.game === 'word') {
    return row.solved
      ? t('leaderboards.guesses', { count: row.attempts }, row.attempts)
      : t('leaderboards.unsolved')
  }
  if (props.game === 'logic') return formatDuration(row.duration_ms)
  // Trivia has half points: 3,5 in Romanian, 3.5 in English.
  const points = new Intl.NumberFormat(locale.value).format(row.score)
  return t('leaderboards.points', { points }, row.score)
}
</script>

<template>
  <table class="leaderboard-table" data-test="leaderboard-table">
    <thead>
      <tr>
        <th scope="col" class="leaderboard-table__rank">{{ t('leaderboards.rank') }}</th>
        <th scope="col">{{ t('leaderboards.player') }}</th>
        <th scope="col" class="leaderboard-table__number">{{ t('leaderboards.result') }}</th>
        <th v-if="game !== 'logic'" scope="col" class="leaderboard-table__number">
          {{ t('common.time') }}
        </th>
      </tr>
    </thead>
    <tbody>
      <template v-for="row in board.entries" :key="row.rank + row.name">
        <tr
          :class="{ 'leaderboard-table__row--me': row.is_me }"
          :aria-current="row.is_me ? 'true' : undefined"
          data-test="leaderboard-row"
        >
          <td class="leaderboard-table__rank">{{ row.rank }}</td>
          <td>
            {{ row.name }}
            <span v-if="row.is_me" class="leaderboard-table__you">{{ t('leaderboards.you') }}</span>
          </td>
          <td class="leaderboard-table__number">{{ resultText(row) }}</td>
          <td v-if="game !== 'logic'" class="leaderboard-table__number">
            {{ formatDuration(row.duration_ms) }}
          </td>
        </tr>
      </template>
      <template v-if="meBelow">
        <tr class="leaderboard-table__gap" aria-hidden="true">
          <td :colspan="game === 'logic' ? 3 : 4">⋮</td>
        </tr>
        <tr class="leaderboard-table__row--me" aria-current="true" data-test="leaderboard-me-below">
          <td class="leaderboard-table__rank">{{ meBelow.rank }}</td>
          <td>
            {{ meBelow.name }}
            <span class="leaderboard-table__you">{{ t('leaderboards.you') }}</span>
          </td>
          <td class="leaderboard-table__number">{{ resultText(meBelow) }}</td>
          <td v-if="game !== 'logic'" class="leaderboard-table__number">
            {{ formatDuration(meBelow.duration_ms) }}
          </td>
        </tr>
      </template>
    </tbody>
  </table>
</template>

<style scoped>
.leaderboard-table {
  width: 100%;
  border-collapse: collapse;
}

.leaderboard-table th,
.leaderboard-table td {
  padding: 0.55rem 0.6rem;
  border-bottom: 1px solid var(--dz-border);
  text-align: left;
}

.leaderboard-table th {
  color: var(--dz-text-muted);
  font-size: 0.85rem;
  font-weight: 600;
}

.leaderboard-table__rank {
  width: 3rem;
  font-weight: 700;
}

.leaderboard-table__number {
  text-align: right !important;
  white-space: nowrap;
}

.leaderboard-table__row--me td {
  background: var(--dz-primary);
  color: var(--dz-on-primary);
  font-weight: 700;
}

.leaderboard-table__you {
  margin-left: 0.4rem;
  font-size: 0.8rem;
  font-weight: 600;
}

.leaderboard-table__gap td {
  padding: 0.1rem;
  color: var(--dz-text-muted);
  text-align: center;
}
</style>
