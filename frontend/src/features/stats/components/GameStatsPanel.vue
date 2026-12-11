<!--
  GameStatsPanel: a "Stats" button on a game's card that opens a small panel with the player's
  stats for that game. Guests are asked to sign in instead. All cards share one stats request.
-->
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

import AppSpinner from '@/shared/components/AppSpinner.vue'
import LockedPage from '@/shared/components/LockedPage.vue'

import { useGameStatsQuery } from '../api/queries'
import type { GameKey } from '../types'
import GameStatsList from './GameStatsList.vue'

const props = defineProps<{ game: GameKey }>()

const { t } = useI18n()

const open = ref(false)
const query = useGameStatsQuery()
const stats = computed(() => query.data.value)
const panelId = computed(() => `game-stats-panel-${props.game}`)
</script>

<template>
  <div class="game-stats-panel">
    <button
      type="button"
      class="game-stats-panel__toggle"
      :aria-expanded="open"
      :aria-controls="panelId"
      :data-test="`game-stats-toggle-${game}`"
      @click="open = !open"
    >
      <i class="pi pi-chart-bar" aria-hidden="true" />
      <span>{{ t(open ? 'stats.hide' : 'stats.show') }}</span>
      <i :class="['pi', open ? 'pi-chevron-up' : 'pi-chevron-down']" aria-hidden="true" />
    </button>
    <div v-if="open" :id="panelId" class="game-stats-panel__body">
      <AppSpinner v-if="query.isPending.value" :aria-label="t('stats.loading')" />
      <p v-else-if="query.isError.value" class="game-stats-panel__error">
        {{ t('stats.error') }}
      </p>
      <LockedPage
        v-else-if="stats === null"
        variant="signIn"
        compact
        :message="t('stats.signIn')"
      />
      <GameStatsList v-else-if="stats" :game="game" :stats="stats" />
    </div>
  </div>
</template>

<style scoped>
.game-stats-panel__toggle {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.25rem 0;
  border: none;
  background: none;
  color: var(--dz-text-muted);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.game-stats-panel__toggle:hover {
  color: var(--dz-text);
}

.game-stats-panel__body {
  display: flex;
  justify-content: center;
  margin-top: 0.5rem;
  padding: 0.75rem;
  border: 1px solid var(--dz-border);
  border-radius: 0.5rem;
}

.game-stats-panel__body > * {
  width: 100%;
}

.game-stats-panel__error {
  margin: 0;
  color: var(--dz-accent-strong);
  text-align: center;
}
</style>
