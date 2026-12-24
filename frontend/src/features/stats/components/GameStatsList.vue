<!--
  GameStatsList: one game's stats as label and value pairs, e.g. Word's games played, win rate
  and average attempts. A value with nothing to average yet shows a dash. `tiles` shows each
  pair on its own white tile (a game's landing page).
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { formatDuration } from '@/shared/utils/formatDuration'

import type { GameKey, GameStats } from '../types'

const props = defineProps<{ game: GameKey; stats: GameStats; tiles?: boolean }>()

const { t, locale } = useI18n()

function number(value: number | null, digits = 1): string {
  if (value === null) return t('stats.none')
  return new Intl.NumberFormat(locale.value, { maximumFractionDigits: digits }).format(value)
}

function duration(ms: number | null): string {
  return ms === null ? t('stats.none') : formatDuration(ms)
}

/** The rows of the game's stats: [i18n key of the label, shown value]. */
const rows = computed<[string, string][]>(() => {
  const { stats } = props
  switch (props.game) {
    case 'word':
      return [
        ['stats.played', number(stats.word.played)],
        [
          'stats.winRate',
          stats.word.win_rate === null ? t('stats.none') : `${number(stats.word.win_rate)}%`,
        ],
        ['stats.avgAttempts', number(stats.word.avg_attempts)],
      ]
    case 'logic':
      return [
        ['stats.played', number(stats.logic.played)],
        ['stats.avgSolveTime', duration(stats.logic.avg_solve_ms)],
        ['stats.bestSolveTime', duration(stats.logic.best_solve_ms)],
      ]
    case 'math':
      return [
        ['stats.played', number(stats.math.played)],
        ['stats.avgScore', number(stats.math.avg_score)],
        ['stats.exactSolves', number(stats.math.exact_solves)],
      ]
    case 'trivia':
      return [
        ['stats.played', number(stats.trivia.played)],
        [
          'stats.avgScoreOutOf5',
          stats.trivia.avg_score === null ? t('stats.none') : `${number(stats.trivia.avg_score)}/5`,
        ],
        ['stats.perfectQuizzes', number(stats.trivia.perfect_quizzes)],
      ]
    case 'geo':
      return [
        ['stats.played', number(stats.geo.played)],
        ['stats.avgTotal', number(stats.geo.avg_score, 0)],
        ['stats.bestTotal', number(stats.geo.best_score)],
      ]
    case 'groups':
      return [
        ['stats.played', number(stats.groups.played)],
        [
          'stats.winRate',
          stats.groups.win_rate === null ? t('stats.none') : `${number(stats.groups.win_rate)}%`,
        ],
        ['stats.perfectGames', number(stats.groups.perfect_games)],
      ]
  }
  return []
})
</script>

<template>
  <dl
    class="game-stats-list"
    :class="{ 'game-stats-list--tiles': tiles }"
    :data-test="`game-stats-${game}`"
  >
    <div v-for="[label, value] in rows" :key="label" class="game-stats-list__row">
      <dt>{{ t(label) }}</dt>
      <dd>{{ value }}</dd>
    </div>
  </dl>
</template>

<style scoped>
.game-stats-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.5rem;
  margin: 0;
}

.game-stats-list__row {
  display: flex;
  flex-direction: column-reverse;
  align-items: center;
  gap: 0.15rem;
  text-align: center;
}

.game-stats-list dt {
  color: var(--dz-text-muted);
  font-size: 0.75rem;
}

.game-stats-list dd {
  margin: 0;
  color: var(--dz-text);
  font-size: 1.125rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.game-stats-list--tiles {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.game-stats-list--tiles .game-stats-list__row {
  flex: 1 1 7rem;
  align-items: flex-start;
  gap: 0.25rem;
  padding: 0.75rem 0.875rem;
  border-radius: 18px;
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-outline);
  text-align: left;
}

.game-stats-list--tiles dt {
  font-size: 0.8125rem;
}

.game-stats-list--tiles dd {
  font-size: 1.75rem;
  line-height: 1;
}
</style>
