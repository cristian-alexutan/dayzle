<!-- LeaderboardTable: the ranked players of a game, with the viewer's row highlighted. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { formatDuration } from '@/shared/utils/formatDuration'

import type { Leaderboard, LeaderboardRow } from '../types'

const props = defineProps<{ board: Leaderboard }>()

const { t, locale } = useI18n()

/** The viewer's row is shown under the top, after a gap, when it isn't in it. */
const meBelow = computed(() => {
  const me = props.board.me
  return me && !props.board.entries.some((row) => row.is_me) ? me : null
})

/** The time, or a dash for a given-up Logic game, which has no solve time. */
function timeText(row: LeaderboardRow): string {
  return row.duration_ms === null ? '—' : formatDuration(row.duration_ms)
}

/** The score the board ranks by, as the game's result screen shows it. */
function resultText(row: LeaderboardRow): string {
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
        <th scope="col" class="leaderboard-table__number">{{ t('common.time') }}</th>
      </tr>
    </thead>
    <tbody>
      <!-- The rows hold no state and are replaced on every load, so the index is a safe key. -->
      <template v-for="(row, index) in board.entries" :key="index">
        <tr
          :class="{ 'leaderboard-table__row--me': row.is_me }"
          :aria-current="row.is_me ? 'true' : undefined"
          data-test="leaderboard-row"
        >
          <td class="leaderboard-table__rank">{{ row.rank }}</td>
          <td>
            {{ row.name }}
            <span v-if="row.is_me" class="leaderboard-table__you">{{ t('leaderboards.you') }}</span>
            <span v-if="row.given_up" class="leaderboard-table__gave-up" data-test="gave-up">
              {{ t('leaderboards.gaveUp') }}
            </span>
          </td>
          <td class="leaderboard-table__number">{{ resultText(row) }}</td>
          <td class="leaderboard-table__number">
            {{ timeText(row) }}
          </td>
        </tr>
      </template>
      <template v-if="meBelow">
        <tr class="leaderboard-table__gap" aria-hidden="true">
          <td colspan="4">⋮</td>
        </tr>
        <tr class="leaderboard-table__row--me" aria-current="true" data-test="leaderboard-me-below">
          <td class="leaderboard-table__rank">{{ meBelow.rank }}</td>
          <td>
            {{ meBelow.name }}
            <span class="leaderboard-table__you">{{ t('leaderboards.you') }}</span>
            <span v-if="meBelow.given_up" class="leaderboard-table__gave-up">
              {{ t('leaderboards.gaveUp') }}
            </span>
          </td>
          <td class="leaderboard-table__number">{{ resultText(meBelow) }}</td>
          <td class="leaderboard-table__number">
            {{ timeText(meBelow) }}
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

.leaderboard-table__gave-up {
  margin-left: 0.4rem;
  color: var(--dz-text-muted);
  font-size: 0.8rem;
  font-style: italic;
}

.leaderboard-table__row--me .leaderboard-table__gave-up {
  color: inherit;
}

.leaderboard-table__gap td {
  padding: 0.1rem;
  color: var(--dz-text-muted);
  text-align: center;
}
</style>
