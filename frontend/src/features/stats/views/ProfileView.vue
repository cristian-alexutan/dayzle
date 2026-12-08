<!-- ProfileView: the player's streaks: the daily streak and one per game, current and best. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppCard from '@/shared/components/AppCard.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import GameShell from '@/shared/components/GameShell.vue'
import SignInPrompt from '@/shared/components/SignInPrompt.vue'
import StreakBadge from '@/shared/components/StreakBadge.vue'

import { useStreaksQuery } from '../api/queries'
import { GAME_KEYS } from '../types'

const { t } = useI18n()

const query = useStreaksQuery()
const streaks = computed(() => query.data.value)
</script>

<template>
  <GameShell :title="t('profile.title')">
    <AppSpinner v-if="query.isPending.value" :aria-label="t('profile.loading')" />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('profile.error')"
      retryable
      @retry="query.refetch()"
    />
    <SignInPrompt v-else-if="streaks === null" :message="t('common.streak.signIn')" />
    <AppCard v-else-if="streaks" class="profile-streaks" data-test="profile-streaks">
      <template #title>{{ t('profile.streaks') }}</template>
      <template #content>
        <div class="profile-streaks__platform" data-test="platform-streak">
          <span class="profile-streaks__label">{{ t('common.streak.platform') }}</span>
          <StreakBadge :count="streaks.platform.current" size="large" />
          <span class="profile-streaks__best">
            {{ t('common.streak.best', { days: t('common.streak.days', streaks.platform.best) }) }}
          </span>
        </div>
        <table class="profile-streaks__table">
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
    </AppCard>
  </GameShell>
</template>

<style scoped>
.profile-streaks {
  width: 100%;
  border: 1px solid var(--dz-border);
}

.profile-streaks__platform {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  margin-bottom: 1.25rem;
}

.profile-streaks__label,
.profile-streaks__best {
  color: var(--dz-text-muted);
}

.profile-streaks__table {
  width: 100%;
  border-collapse: collapse;
}

.profile-streaks__table th,
.profile-streaks__table td {
  padding: 0.5rem 0.25rem;
  border-bottom: 1px solid var(--dz-border);
  text-align: left;
}

.profile-streaks__table thead th {
  color: var(--dz-text-muted);
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
</style>
