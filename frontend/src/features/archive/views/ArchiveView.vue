<!--
  ArchiveView: the past puzzles of every game (or of one, with `?game=`) on a month calendar.
  Each day has a dot per puzzle in its game's color: full when played, half when in progress,
  an outline when not played. Picking a day lists its puzzles beside the calendar, with Play or
  Continue. Subscribers and admins can play them; everyone else sees the page locked. The
  backend refuses the archive to anyone else.
-->
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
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
import { formatMonth, monthOf, monthWeeks, weekdayNames } from '../calendar'
import type { ArchiveEntry, GameKey } from '../types'

const GAMES: readonly GameKey[] = ['word', 'logic', 'math', 'trivia', 'geo', 'between']

const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()

const game = computed(() => {
  const value = route.query.game
  return GAMES.find((key) => key === value)
})

const query = useArchiveQuery(game)
const status = computed(() => archiveErrorStatus(query.error.value))

/** Each day's puzzles, in the order of the games. */
const byDate = computed(() => {
  const groups = new Map<string, ArchiveEntry[]>()
  for (const entry of query.data.value ?? []) {
    groups.set(entry.date, [...(groups.get(entry.date) ?? []), entry])
  }
  for (const entries of groups.values()) {
    entries.sort((a, b) => GAMES.indexOf(a.game) - GAMES.indexOf(b.game))
  }
  return groups
})

const dates = computed(() => [...byDate.value.keys()].sort())
/** The months that have a puzzle, oldest first: the arrows skip the months between them. */
const months = computed(() => [...new Set(dates.value.map(monthOf))])

/** The month on show and the day picked: the latest day with a puzzle until the player picks. */
const month = ref<string | null>(null)
const selected = ref<string | null>(null)

watch(
  dates,
  (all) => {
    if (selected.value && byDate.value.has(selected.value)) return
    const latest = all[all.length - 1] ?? null
    selected.value = latest
    month.value = latest && monthOf(latest)
  },
  { immediate: true },
)

const weeks = computed(() => (month.value ? monthWeeks(month.value) : []))
const weekdays = computed(() => weekdayNames(locale.value))
const monthLabel = computed(() => (month.value ? formatMonth(month.value, locale.value) : ''))
const selectedEntries = computed(() => (selected.value ? byDate.value.get(selected.value) : []))

const previousMonth = computed(() => {
  const earlier = months.value.filter((m) => month.value !== null && m < month.value)
  return earlier[earlier.length - 1] ?? null
})
const nextMonth = computed(
  () => months.value.find((m) => month.value !== null && m > month.value) ?? null,
)

function dayNumber(date: string) {
  return Number(date.slice(8))
}

function dayLabel(date: string) {
  const entries = byDate.value.get(date) ?? []
  const done = entries.filter((entry) => entry.status === 'completed').length
  const text = formatGameDay(date, locale.value)
  return entries.length
    ? `${text}: ${t('archive.dayPlayed', { done, total: entries.length })}`
    : text
}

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
      <p v-else-if="!dates.length" class="archive__empty" data-test="archive-empty">
        {{ t('archive.empty') }}
      </p>

      <div v-else class="archive__layout">
        <section class="archive-cal" :aria-label="t('archive.calendar')">
          <header class="archive-cal__header">
            <AppButton
              icon="pi pi-chevron-left"
              severity="secondary"
              text
              rounded
              :aria-label="t('archive.previousMonth')"
              :disabled="!previousMonth"
              data-test="previous-month"
              @click="month = previousMonth"
            />
            <h2 class="archive-cal__month" aria-live="polite" data-test="month">
              {{ monthLabel }}
            </h2>
            <AppButton
              icon="pi pi-chevron-right"
              severity="secondary"
              text
              rounded
              :aria-label="t('archive.nextMonth')"
              :disabled="!nextMonth"
              data-test="next-month"
              @click="month = nextMonth"
            />
          </header>

          <div class="archive-cal__grid">
            <span
              v-for="name in weekdays"
              :key="name"
              class="archive-cal__weekday"
              aria-hidden="true"
            >
              {{ name }}
            </span>
            <template v-for="(week, row) in weeks" :key="row">
              <template v-for="(date, column) in week" :key="`${row}-${column}`">
                <span v-if="!date" class="archive-cal__blank" aria-hidden="true" />
                <button
                  v-else
                  type="button"
                  class="archive-cal__day"
                  :class="{
                    'archive-cal__day--empty': !byDate.has(date),
                    'archive-cal__day--selected': date === selected,
                  }"
                  :disabled="!byDate.has(date)"
                  :aria-pressed="date === selected ? 'true' : 'false'"
                  :aria-label="dayLabel(date)"
                  :data-test="`day-${date}`"
                  @click="selected = date"
                >
                  <span class="archive-cal__number">{{ dayNumber(date) }}</span>
                  <span v-if="byDate.has(date)" class="archive-cal__dots" aria-hidden="true">
                    <span
                      v-for="entry in byDate.get(date)"
                      :key="entry.game"
                      class="archive-cal__dot"
                      :class="[gameThemeClass(entry.game), `archive-cal__dot--${entry.status}`]"
                    />
                  </span>
                </button>
              </template>
            </template>
          </div>

          <ul class="archive-cal__legend">
            <li v-for="key in ['completed', 'in_progress', 'not_played'] as const" :key="key">
              <span class="archive-cal__dot" :class="`archive-cal__dot--${key}`" />
              {{ t(`archive.status.${key}`) }}
            </li>
          </ul>
        </section>

        <section v-if="selected" class="archive__day" aria-live="polite" data-test="archive-day">
          <h2 class="archive__date">{{ formatGameDay(selected, locale) }}</h2>
          <ul class="archive__list">
            <li v-for="entry in selectedEntries" :key="entry.game" class="archive__entry">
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
      </div>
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

/* The calendar, with the picked day beside it on a wide screen and under it on a narrow one. */
.archive__layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
  align-items: start;
  width: 100%;
}

@media (min-width: 56rem) {
  .archive__layout {
    grid-template-columns: minmax(0, 1fr) minmax(0, 22rem);
  }
}

.archive-cal,
.archive__day {
  box-sizing: border-box;
  padding: 1rem 1.25rem 1.25rem;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
}

.archive-cal__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.75rem;
}

.archive-cal__month {
  margin: 0;
  font-size: 1.375rem;
}

.archive-cal__grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 0.375rem;
}

.archive-cal__weekday {
  padding-bottom: 0.25rem;
  color: var(--dz-text-muted);
  font-size: 0.8125rem;
  font-weight: 600;
  text-align: center;
  text-transform: capitalize;
}

/* A day: its number on top and a dot per puzzle under it. */
.archive-cal__day {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  gap: 0.25rem;
  min-height: 4.25rem;
  padding: 0.5rem 0.25rem;
  border: 0;
  border-radius: 14px;
  background: var(--dz-surface-soft);
  color: var(--dz-text);
  font: inherit;
  font-weight: 700;
  cursor: pointer;
  transition: transform 0.1s;
}

.archive-cal__day:hover:not(:disabled) {
  transform: translateY(-2px);
}

.archive-cal__day:focus-visible {
  outline: 3px solid var(--dz-ink);
  outline-offset: 2px;
}

.archive-cal__day--empty {
  background: transparent;
  color: var(--dz-text-muted);
  font-weight: 500;
  cursor: default;
  opacity: 0.6;
}

.archive-cal__day--selected {
  background: var(--dz-ink);
  color: var(--dz-on-ink);
}

.archive-cal__number {
  font-size: 1rem;
  line-height: 1;
}

.archive-cal__dots {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 3px;
}

/* A puzzle's dot: full when played, half when in progress, an outline when not played. */
.archive-cal__dot {
  display: inline-block;
  width: 0.625rem;
  height: 0.625rem;
  box-sizing: border-box;
  border: 2px solid var(--dz-game-shadow, var(--dz-text-muted));
  border-radius: 50%;
}

.archive-cal__dot--completed {
  background: var(--dz-game-shadow, var(--dz-text-muted));
}

.archive-cal__dot--in_progress {
  background: linear-gradient(
    90deg,
    var(--dz-game-shadow, var(--dz-text-muted)) 50%,
    transparent 50%
  );
}

.archive-cal__day--selected .archive-cal__dot {
  border-color: var(--dz-game, var(--dz-on-ink));
}

.archive-cal__day--selected .archive-cal__dot--completed {
  background: var(--dz-game, var(--dz-on-ink));
}

.archive-cal__day--selected .archive-cal__dot--in_progress {
  background: linear-gradient(90deg, var(--dz-game, var(--dz-on-ink)) 50%, transparent 50%);
}

.archive-cal__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1.25rem;
  margin: 1rem 0 0;
  padding: 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  list-style: none;
}

.archive-cal__legend li {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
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
