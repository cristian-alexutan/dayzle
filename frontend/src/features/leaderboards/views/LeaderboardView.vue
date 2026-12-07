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
  <GameShell :title="t('leaderboards.title')" data-test="leaderboard-view">
    <nav class="leaderboard__games" :aria-label="t('leaderboards.games')">
      <RouterLink
        v-for="key in GAMES"
        :key="key"
        :to="`/leaderboards/${key}`"
        class="leaderboard__game"
        :class="{ 'leaderboard__game--active': key === game }"
        :aria-current="key === game ? 'page' : undefined"
        :data-test="`leaderboard-game-${key}`"
      >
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
        <p class="leaderboard__date">{{ t('leaderboards.today') }}</p>
        <LeaderboardTable v-if="board.entries.length" :game="game" :board="board" />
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
  justify-content: center;
  gap: 0.4rem;
}

.leaderboard__game {
  padding: 0.35rem 0.8rem;
  border: 1px solid var(--dz-border);
  border-radius: 9999px;
  color: var(--dz-text-muted);
  font-size: 0.9rem;
  font-weight: 600;
  text-decoration: none;
}

.leaderboard__game:hover {
  border-color: var(--dz-border-strong);
  color: var(--dz-text);
}

.leaderboard__game--active {
  border-color: var(--dz-primary);
  background: var(--dz-primary);
  color: var(--dz-on-primary);
}

.leaderboard__scopes {
  display: flex;
  width: 100%;
  max-width: 20rem;
  padding: 0.25rem;
  border: 1px solid var(--dz-border-strong);
  border-radius: 9999px;
  background: var(--dz-surface);
}

.leaderboard__scope {
  display: inline-flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  padding: 0.45rem 0.75rem;
  border: none;
  border-radius: 9999px;
  background: none;
  color: var(--dz-text);
  font: inherit;
  font-weight: 700;
  cursor: pointer;
}

.leaderboard__scope:hover {
  background: var(--dz-page);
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

.leaderboard__date,
.leaderboard__note {
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 0.9rem;
  text-align: center;
}
</style>
