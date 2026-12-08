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
  <GameShell :title="t('archive.title')">
    <p class="archive__subtitle">{{ t('archive.subtitle') }}</p>

    <LockedPage v-if="status === 401" variant="signIn" :message="t('archive.signIn')" />
    <LockedPage v-else-if="status === 403" variant="subscribe" />

    <template v-else>
      <div class="archive__filters" role="group" :aria-label="t('archive.filter')">
        <AppButton
          :label="t('archive.all')"
          :severity="game ? 'secondary' : undefined"
          rounded
          size="small"
          data-test="filter-all"
          @click="pickGame(undefined)"
        />
        <AppButton
          v-for="key in GAMES"
          :key="key"
          :label="t(`home.games.${key}.title`)"
          :severity="game === key ? undefined : 'secondary'"
          rounded
          size="small"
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
              <span class="archive__game">{{ t(`home.games.${entry.game}.title`) }}</span>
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
                rounded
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
.archive__subtitle {
  margin: 0;
  color: var(--dz-text-muted);
  text-align: center;
}

.archive__filters {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.4rem;
}

.archive__empty {
  color: var(--dz-text-muted);
}

.archive__day {
  width: 100%;
}

.archive__date::first-letter {
  text-transform: uppercase;
}

.archive__date {
  margin: 0.5rem 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--dz-text);
}

.archive__list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.archive__entry {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.6rem 0.9rem;
  border: 1px solid var(--dz-border);
  border-radius: 0.75rem;
  background: var(--dz-surface);
}

.archive__game {
  flex: 1;
  font-weight: 700;
  color: var(--dz-text);
}

.archive__status {
  font-size: 0.85rem;
  color: var(--dz-text-muted);
}

.archive__status--completed {
  color: var(--dz-primary-strong);
  font-weight: 700;
}
</style>
