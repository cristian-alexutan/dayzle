<!--
  ProfileGameStats: the stats section of the profile page, one card per game. A guest sees the
  "sign in" message instead.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppCard from '@/shared/components/AppCard.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import LockedPage from '@/shared/components/LockedPage.vue'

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
      <AppCard
        v-for="game in GAME_KEYS"
        :key="game"
        class="game-stats__card"
        :data-test="`profile-stats-${game}`"
      >
        <template #title>{{ t(`home.games.${game}.title`) }}</template>
        <template #content>
          <GameStatsList :game="game" :stats="stats" />
        </template>
      </AppCard>
    </div>
  </section>
</template>

<style scoped>
.game-stats__title {
  margin: 0 0 0.75rem;
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--dz-text);
}

.game-stats__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
  gap: 1rem;
}

.game-stats__card {
  border: 1px solid var(--dz-border);
}
</style>
