<!--
  ArchiveView: the past puzzles of every game (or of one, with `?game=`) by date, with the ones
  the player already played. Subscribers and admins can play them; everyone else sees the page
  locked. The backend refuses the archive to anyone else.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'

import AppButton from '@/shared/components/AppButton.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import GameShell from '@/shared/components/GameShell.vue'
import LockedPage from '@/shared/components/LockedPage.vue'
import { GAME_ICONS, gameThemeClass } from '@/shared/games'
import { formatGameDay } from '@/shared/utils/formatGameDay'

import { archiveErrorStatus, useArchiveQuery } from '../api/queries'
import type { ArchiveEntry, GameKey } from '../types'

const GAMES: readonly GameKey[] = ['word', 'logic', 'math', 'trivia', 'geo']

const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()

const game = computed(() => {
  const value = route.query.game
  return GAMES.find((key) => key === value)
})

const query = useArchiveQuery(game)
const status = computed(() => archiveErrorStatus(query.error.value))

/** Entries grouped by day, newest first (the backend already sorts them that way). */
const days = computed(() => {
  const groups = new Map<string, ArchiveEntry[]>()
  for (const entry of query.data.value ?? []) {
    groups.set(entry.date, [...(groups.get(entry.date) ?? []), entry])
  }
  return [...groups.entries()].map(([date, entries]) => ({ date, entries }))
})

function pickGame(key: GameKey | undefined) {
  router.replace({ path: '/archive', query: key ? { game: key } : {} })
}

function playPath(entry: ArchiveEntry) {
  return `/games/${entry.game}/archive/${entry.date}`
}
</script>

<template>
  <GameShell :title="t('archive.title')" :subtitle="t('archive.subtitle')" wide>
    <LockedPage v-if="status === 401" variant="signIn" :message="t('archive.signIn')" />
    <LockedPage v-else-if="status === 403" variant="subscribe" />

    <template v-else>
      <div class="archive__filters" role="group" :aria-label="t('archive.filter')">
        <AppButton
          class="archive__filter"
          :label="t('archive.all')"
          :severity="game ? 'secondary' : undefined"
          size="small"
          :aria-pressed="game ? 'false' : 'true'"
          data-test="filter-all"
          @click="pickGame(undefined)"
        />
        <AppButton
          v-for="key in GAMES"
          :key="key"
          class="archive__filter archive__filter--game"
          :class="gameThemeClass(key)"
          :label="t(`home.games.${key}.title`)"
          :severity="game === key ? undefined : 'secondary'"
          size="small"
          :aria-pressed="game === key ? 'true' : 'false'"
          :data-test="`filter-${key}`"
          @click="pickGame(key)"
        />
      </div>

      <AppSpinner v-if="query.isPending.value" :aria-label="t('archive.loading')" />
      <ErrorState
        v-else-if="query.isError.value"
        :message="t('archive.errors.generic')"
        retryable
        @retry="query.refetch()"
      />
      <p v-else-if="!days.length" class="archive__empty" data-test="archive-empty">
        {{ t('archive.empty') }}
      </p>

      <template v-else>
        <section v-for="day in days" :key="day.date" class="archive__day" data-test="archive-day">
          <h2 class="archive__date">{{ formatGameDay(day.date, locale) }}</h2>
          <ul class="archive__list">
            <li v-for="entry in day.entries" :key="entry.game" class="archive__entry">
              <span class="archive__game">
                <span
                  class="archive__sticker"
                  :class="gameThemeClass(entry.game)"
                  aria-hidden="true"
                >
                  <i :class="GAME_ICONS[entry.game]" />
                </span>
                {{ t(`home.games.${entry.game}.title`) }}
              </span>
              <span
                class="archive__status"
                :class="`archive__status--${entry.status}`"
                :data-test="`status-${entry.game}-${entry.date}`"
              >
                {{ t(`archive.status.${entry.status}`) }}
              </span>
              <AppButton
                v-if="entry.status !== 'completed'"
                :label="t(entry.status === 'in_progress' ? 'archive.continue' : 'archive.play')"
                icon="pi pi-play"
                size="small"
                :data-test="`play-${entry.game}-${entry.date}`"
                @click="router.push(playPath(entry))"
              />
            </li>
          </ul>
        </section>
      </template>
    </template>
  </GameShell>
</template>

<style scoped>
.archive__filters {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  width: 100%;
}

/* Filter pills; a game's has a dot in its color. */
.archive__filter.p-button {
  border-radius: var(--dz-radius-pill);
}

.archive__filter--game.p-button::before {
  content: '';
  width: 0.75rem;
  height: 0.75rem;
  border-radius: 50%;
  background: var(--dz-game);
}

.archive__empty {
  color: var(--dz-text-muted);
}

/* Each day is a white card: its date on top, one row per game. */
.archive__day {
  width: 100%;
  box-sizing: border-box;
  padding: 1rem 1.25rem 1.25rem;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
}

.archive__date::first-letter {
  text-transform: uppercase;
}

.archive__date {
  margin: 0 0 0.75rem;
  color: var(--dz-text);
  font-size: 1.125rem;
  font-weight: 700;
}

.archive__list {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
}

.archive__entry {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  padding: 0.625rem 0;
  border-top: 2px solid var(--dz-border);
}

.archive__entry:first-child {
  border-top: 0;
}

.archive__game {
  display: inline-flex;
  flex: 1;
  align-items: center;
  gap: 0.75rem;
  color: var(--dz-text);
  font-weight: 600;
}

/* The game's sticker, small and tilted. */
.archive__sticker {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  box-sizing: border-box;
  border: 3px solid var(--dz-sticker-edge);
  border-radius: 11px;
  background: var(--dz-game);
  box-shadow: 0 3px 0 var(--dz-game-shadow);
  color: var(--dz-on-game);
  font-size: 0.9375rem;
  rotate: -4deg;
}

.archive__entry:nth-child(even) .archive__sticker {
  rotate: 3deg;
}

.archive__status {
  padding: 0.25rem 0.75rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface-soft);
  color: var(--dz-text-muted);
  font-size: 0.8125rem;
  font-weight: 600;
}

.archive__status--completed {
  color: var(--dz-primary-strong);
}

.archive__status--in_progress {
  color: var(--dz-link);
}
</style>
