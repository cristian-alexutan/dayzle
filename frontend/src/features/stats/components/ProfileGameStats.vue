<!--
  ProfileGameStats: the stats section of the profile page, one card per game. A guest sees the
  "sign in" message instead.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import LockedPage from '@/shared/components/LockedPage.vue'
import { gameThemeClass } from '@/shared/games'

import { useGameStatsQuery } from '../api/queries'
import { GAME_KEYS } from '../types'
import GameStatsList from './GameStatsList.vue'

const { t } = useI18n()
const query = useGameStatsQuery()
const stats = computed(() => query.data.value)
</script>

<template>
  <section class="game-stats" data-test="profile-stats">
    <h2 class="game-stats__title">{{ t('stats.title') }}</h2>

    <AppSpinner v-if="query.isPending.value" :aria-label="t('stats.loading')" />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('stats.error')"
      retryable
      @retry="query.refetch()"
    />
    <LockedPage v-else-if="stats === null" variant="signIn" :message="t('stats.signIn')" />
    <div v-else-if="stats" class="game-stats__grid">
      <article
        v-for="game in GAME_KEYS"
        :key="game"
        class="game-stats__card"
        :class="gameThemeClass(game)"
        :data-test="`profile-stats-${game}`"
      >
        <h3 class="game-stats__game">{{ t(`home.games.${game}.title`) }}</h3>
        <GameStatsList :game="game" :stats="stats" />
      </article>
    </div>
  </section>
</template>

<style scoped>
.game-stats__title {
  margin: 0 0 0.875rem;
  color: var(--dz-text);
  font-size: 1.75rem;
  font-weight: 700;
}

.game-stats__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: 1rem;
}

/* A sticker in the game's color, its numbers in ink. */
.game-stats__card {
  padding: 1rem 1.125rem;
  border: 4px solid var(--dz-sticker-edge);
  border-radius: 22px;
  background: var(--dz-game);
  box-shadow: 0 5px 0 var(--dz-game-shadow);
  color: var(--dz-on-game);
}

.game-stats__card :deep(dt),
.game-stats__card :deep(dd) {
  color: var(--dz-on-game);
}

.game-stats__card :deep(dt) {
  font-weight: 500;
}

.game-stats__game {
  margin: 0 0 0.625rem;
  font-size: 1.125rem;
  font-weight: 700;
}
</style>
