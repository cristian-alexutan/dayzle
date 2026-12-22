<!--
  ResultCard: Summary of a finished game: its big result on a sticker in the game's color (inside
  a `gameThemeClass` element, such as a result dialog with `game`), game details and time. With
  `game`, it links to that game's leaderboard.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import { formatDuration } from '../utils/formatDuration'
import AppCard from './AppCard.vue'

defineProps<{ result: string; durationMs: number | null; game?: string }>()

const { t } = useI18n()
</script>

<template>
  <AppCard class="result-card">
    <template #title>
      <span class="result-card__result">{{ result }}</span>
    </template>
    <template #content>
      <slot />
      <p v-if="durationMs !== null" class="result-card__time">
        <i class="pi pi-clock" aria-hidden="true" />
        {{ t('common.time') }}: {{ formatDuration(durationMs) }}
      </p>
      <p v-if="game" class="result-card__leaderboard">
        <RouterLink :to="`/leaderboards/${game}`" data-test="result-leaderboard-link">
          <i class="pi pi-trophy" aria-hidden="true" />
          {{ t('common.seeLeaderboard') }}
        </RouterLink>
      </p>
    </template>
  </AppCard>
</template>

<style scoped>
.result-card {
  --p-card-background: transparent;
  --p-card-shadow: none;
  --p-card-body-padding: 0;
  text-align: center;
}

.result-card :deep(.p-card-title) {
  display: flex;
  justify-content: center;
  margin-bottom: 1rem;
}

/* The result on a sticker in the game's color, tilted a little. */
.result-card__result {
  display: inline-block;
  min-width: 8rem;
  padding: 0.75rem 1.5rem;
  box-sizing: border-box;
  border: 5px solid var(--dz-sticker-edge);
  border-radius: 26px;
  background: var(--dz-game, var(--dz-accent));
  box-shadow: 0 7px 0 var(--dz-game-shadow, var(--dz-accent-strong));
  color: var(--dz-on-game);
  font-size: 2.75rem;
  font-weight: 700;
  line-height: 1.1;
  rotate: -2deg;
}

.result-card__leaderboard {
  margin: 1rem 0 0;
}

.result-card__leaderboard a {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.625rem 1.25rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-chip);
  color: var(--dz-text);
  font-weight: 600;
  text-decoration: none;
}

.result-card__time {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0.875rem 0 0;
  color: var(--dz-text-muted);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
</style>
