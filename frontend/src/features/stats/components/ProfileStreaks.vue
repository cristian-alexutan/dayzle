<!--
  ProfileStreaks: the streaks section of the profile page: the daily streak, then each game's
  current and best streak. A guest sees the "sign in" message instead.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import LockedPage from '@/shared/components/LockedPage.vue'
import StreakBadge from '@/shared/components/StreakBadge.vue'

import { useStreaksQuery } from '../api/queries'
import { GAME_KEYS } from '../types'

const { t } = useI18n()
const query = useStreaksQuery()
const streaks = computed(() => query.data.value)
</script>

<template>
  <section class="streaks" data-test="profile-streaks">
    <h2 class="streaks__title">{{ t('profile.streaks') }}</h2>

    <AppSpinner v-if="query.isPending.value" :aria-label="t('profile.loadingStreaks')" />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('profile.streaksError')"
      retryable
      @retry="query.refetch()"
    />
    <LockedPage
      v-else-if="streaks === null"
      variant="signIn"
      :message="t('common.streak.signIn')"
    />
    <template v-else-if="streaks">
      <div class="streaks__platform" data-test="platform-streak">
        <span class="streaks__muted">{{ t('common.streak.platform') }}</span>
        <StreakBadge :count="streaks.platform.current" size="large" />
        <span class="streaks__muted">
          {{ t('common.streak.best', { days: t('common.streak.days', streaks.platform.best) }) }}
        </span>
      </div>
      <table class="streaks__table">
        <thead>
          <tr>
            <th scope="col">{{ t('profile.game') }}</th>
            <th scope="col">{{ t('profile.current') }}</th>
            <th scope="col">{{ t('profile.best') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="game in GAME_KEYS" :key="game" :data-test="`game-streak-${game}`">
            <th scope="row">{{ t(`home.games.${game}.title`) }}</th>
            <td><StreakBadge :count="streaks.games[game].current" /></td>
            <td>{{ t('common.streak.days', streaks.games[game].best) }}</td>
          </tr>
        </tbody>
      </table>
    </template>
  </section>
</template>

<style scoped>
.streaks__title {
  margin: 0 0 0.75rem;
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--dz-text);
}

.streaks__platform {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  margin-bottom: 1.25rem;
}

.streaks__muted {
  color: var(--dz-text-muted);
}

.streaks__table {
  width: 100%;
  border-collapse: collapse;
}

.streaks__table th,
.streaks__table td {
  padding: 0.5rem 0.25rem;
  border-bottom: 1px solid var(--dz-border);
  text-align: left;
}

.streaks__table thead th {
  color: var(--dz-text-muted);
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
</style>
