<!--
  LeaderboardView: today's leaderboard of one game, with a tab per game and Global / Friends tabs.
  Guests can view the global board; the Friends tab asks them to sign in.
-->
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import GameShell from '@/shared/components/GameShell.vue'
import { GAME_ICONS, gameThemeClass } from '@/shared/games'

import { useLeaderboardQuery } from '../api/queries'
import LeaderboardTable from '../components/LeaderboardTable.vue'
import SignInPrompt from '../components/SignInPrompt.vue'
import { GAMES, type GameKey, type Scope } from '../types'

const props = defineProps<{ game: GameKey }>()

const { t } = useI18n()

const SCOPES: readonly Scope[] = ['global', 'friends']
const scope = ref<Scope>('global')

const query = useLeaderboardQuery(() => props.game)
const board = computed(() => query.data.value)
const signedIn = computed(() => board.value?.signed_in === true)
</script>

<template>
  <GameShell
    :title="t('leaderboards.title')"
    :subtitle="t('leaderboards.today')"
    wide
    data-test="leaderboard-view"
  >
    <nav class="leaderboard__games" :aria-label="t('leaderboards.games')">
      <RouterLink
        v-for="key in GAMES"
        :key="key"
        :to="`/leaderboards/${key}`"
        class="leaderboard__game"
        :class="[gameThemeClass(key), { 'leaderboard__game--active': key === game }]"
        :aria-current="key === game ? 'page' : undefined"
        :data-test="`leaderboard-game-${key}`"
      >
        <span class="leaderboard__sticker" aria-hidden="true">
          <i :class="GAME_ICONS[key]" />
        </span>
        {{ t(`home.games.${key}.title`) }}
      </RouterLink>
    </nav>

    <div class="leaderboard__scopes" role="tablist" :aria-label="t('leaderboards.scope')">
      <button
        v-for="item in SCOPES"
        :key="item"
        type="button"
        role="tab"
        class="leaderboard__scope"
        :class="[`leaderboard__scope--${item}`, { 'leaderboard__scope--active': item === scope }]"
        :aria-selected="item === scope"
        :data-test="`leaderboard-scope-${item}`"
        @click="scope = item"
      >
        <i :class="item === 'global' ? 'pi pi-globe' : 'pi pi-users'" aria-hidden="true" />
        {{ t(`leaderboards.scopes.${item}`) }}
      </button>
    </div>

    <section class="leaderboard__panel" role="tabpanel">
      <AppSpinner v-if="query.isPending.value" />
      <ErrorState
        v-else-if="query.isError.value"
        :message="t('leaderboards.errors.generic')"
        retryable
        @retry="query.refetch()"
      />
      <template v-else-if="board && scope === 'global'">
        <LeaderboardTable v-if="board.entries.length" :board="board" />
        <AppMessage v-else severity="secondary" data-test="leaderboard-empty">
          {{ t('leaderboards.empty') }}
        </AppMessage>
        <p v-if="!signedIn" class="leaderboard__note" data-test="leaderboard-guest-note">
          {{ t('leaderboards.guestNote') }}
        </p>
      </template>
      <template v-else-if="board">
        <SignInPrompt v-if="!signedIn" :message="t('leaderboards.friendsSignIn')" />
        <AppMessage v-else severity="secondary" data-test="leaderboard-friends-soon">
          {{ t('leaderboards.friendsSoon') }}
        </AppMessage>
      </template>
    </section>
  </GameShell>
</template>

<style scoped>
.leaderboard__games {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  width: 100%;
}

/* A game is a pill with its small sticker; the open one is white with a ring in its color. */
.leaderboard__game {
  display: inline-flex;
  align-items: center;
  gap: 0.625rem;
  padding: 0.375rem 1rem 0.375rem 0.375rem;
  border-radius: var(--dz-radius-pill);
  color: var(--dz-text);
  font-weight: 600;
  text-decoration: none;
}

.leaderboard__game:hover {
  background: var(--dz-surface);
}

.leaderboard__game--active {
  background: var(--dz-surface);
  box-shadow:
    0 0 0 3px var(--dz-game),
    0 5px 0 var(--dz-game-shadow);
}

.leaderboard__sticker {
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

/* Global or friends: a white pill switch. */
.leaderboard__scopes {
  display: flex;
  align-self: flex-start;
  padding: 0.3rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-chip);
}

.leaderboard__scope {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.625rem 1.125rem;
  border: none;
  border-radius: var(--dz-radius-pill);
  background: none;
  color: var(--dz-text-muted);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

.leaderboard__scope:hover {
  color: var(--dz-text);
}

.leaderboard__scope--active.leaderboard__scope--global {
  background: var(--dz-global);
  color: var(--dz-on-global);
}

.leaderboard__scope--active.leaderboard__scope--friends {
  background: var(--dz-friends);
  color: var(--dz-on-friends);
}

.leaderboard__panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
}

.leaderboard__note {
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 0.9rem;
  text-align: center;
}
</style>
