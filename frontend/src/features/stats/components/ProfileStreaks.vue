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
import { GAME_ICONS, gameThemeClass } from '@/shared/games'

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
      <div class="streaks__card">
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
              <th scope="row">
                <span class="streaks__game">
                  <span class="streaks__sticker" :class="gameThemeClass(game)" aria-hidden="true">
                    <i :class="GAME_ICONS[game]" />
                  </span>
                  {{ t(`home.games.${game}.title`) }}
                </span>
              </th>
              <td><StreakBadge :count="streaks.games[game].current" /></td>
              <td>{{ t('common.streak.days', streaks.games[game].best) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </section>
</template>

<style scoped>
.streaks__title {
  margin: 0 0 0.875rem;
  color: var(--dz-text);
  font-size: 1.75rem;
  font-weight: 700;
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

.streaks__card {
  overflow-x: auto;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
}

.streaks__table {
  width: 100%;
  border-collapse: collapse;
}

.streaks__table th,
.streaks__table td {
  padding: 0.75rem 1.25rem;
  border-top: 2px solid var(--dz-border);
  text-align: left;
}

.streaks__table thead th {
  border-top: 0;
  color: var(--dz-text-muted);
  font-size: 0.8125rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.streaks__table tbody th {
  font-weight: 600;
}

.streaks__game {
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
}

/* The game's sticker, small. */
.streaks__sticker {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 2.125rem;
  height: 2.125rem;
  box-sizing: border-box;
  border: 2px solid var(--dz-sticker-edge);
  border-radius: 11px;
  background: var(--dz-game);
  box-shadow: 0 3px 0 var(--dz-game-shadow);
  color: var(--dz-on-game);
  font-size: 0.9375rem;
  rotate: -4deg;
}

.streaks__table tbody tr:nth-child(even) .streaks__sticker {
  rotate: 3deg;
}
</style>
