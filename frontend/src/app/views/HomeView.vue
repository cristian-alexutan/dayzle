<!--
  HomeView: the five daily games as sticker cards, each in its own color with today's status
  (not played, in progress, or the result) and the way in: Play, Continue or See result, plus
  Practice and the archive. Above them today's date, a greeting and how many games are done;
  beside them the player's daily streak (guests are asked to sign in instead).
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { useStreaksQuery } from '@/api/stats'
import { useSessionQuery } from '@/features/auth'
import { GameStatsPanel } from '@/features/stats'
import LockedPage from '@/shared/components/LockedPage.vue'
import StreakBadge from '@/shared/components/StreakBadge.vue'
import { GAME_ICONS, GAME_KEYS, gameThemeClass, type GameKey } from '@/shared/games'

import { useDailyStatusesQuery, type DailyStatus } from '../api/dailyStatus'

/** Each game's sticker is tilted a little, each its own way. */
const TILT: Record<GameKey, string> = {
  word: '-3deg',
  logic: '2deg',
  math: '-2deg',
  trivia: '3deg',
  geo: '-2.5deg',
}
const WORD_TRIES = 6
const TRIVIA_QUESTIONS = 5
/** Trivia stores half points (a hinted answer is worth half a point). */
const TRIVIA_SCALE = 2

const { t, locale } = useI18n()
const session = useSessionQuery()
/** The player's streaks: null for a guest, undefined while loading or when they can't load. */
const streaksQuery = useStreaksQuery()
const streaks = computed(() => streaksQuery.data.value)
const statuses = useDailyStatusesQuery()

/**
 * Practice is for subscribers and admins; everyone else sees its link with a lock. Until the
 * session has loaded nobody is shown as locked, so subscribers don't see the lock flash.
 */
const practiceLocked = computed(() => {
  const loaded = session.data.value
  if (!loaded) return false
  const tier = loaded.user?.tier
  return tier !== 'subscriber' && tier !== 'admin'
})

const firstName = computed(() => {
  const user = session.data.value?.is_authenticated ? session.data.value.user : null
  if (!user) return null
  return user.first_name || user.display_name.split(/\s+/)[0] || user.username
})

/** "Vineri, 11 decembrie": today in Romania, where the game day is counted. */
const today = computed(() => {
  const text = new Intl.DateTimeFormat(locale.value, {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: 'Europe/Bucharest',
  }).format(new Date())
  return text.charAt(0).toLocaleUpperCase(locale.value) + text.slice(1)
})

function statusOf(game: GameKey): DailyStatus['status'] | undefined {
  return statuses.value[game]?.status
}

const doneCount = computed(() => GAME_KEYS.filter((g) => statusOf(g) === 'completed').length)

/** The short status on a game's card: "Not played", "In progress", or its result. */
function statusLabel(game: GameKey): string | null {
  const daily = statuses.value[game]
  if (!daily) return null
  if (daily.status === 'not_started') return t('home.status.notStarted')
  if (daily.status === 'in_progress') return t('home.status.inProgress')
  if (daily.given_up) return t('home.status.gaveUp')
  if (game === 'word') {
    return daily.solved && daily.guesses
      ? t('home.status.tries', { count: daily.guesses, max: WORD_TRIES })
      : t('home.status.notSolved')
  }
  const score = daily.score ?? 0
  if (game === 'trivia') {
    const correct = (score / TRIVIA_SCALE).toLocaleString(locale.value)
    return t('home.status.correct', { score: correct, max: TRIVIA_QUESTIONS })
  }
  if (!daily.solved && game === 'logic') return t('home.status.notSolved')
  return t('home.status.points', { score: score.toLocaleString(locale.value) })
}

function actionLabel(game: GameKey): string {
  const status = statusOf(game)
  if (status === 'completed') return t('home.seeResult')
  if (status === 'in_progress') return t('home.continue')
  return t('home.play')
}
</script>

<template>
  <main class="home-page" data-test="home-page">
    <div class="home-page__layout">
      <div class="home-page__main">
        <section class="home-page__hero">
          <p class="home-page__date" data-test="home-date">{{ today }}</p>
          <div class="home-page__heading">
            <h1 class="home-page__title" data-test="home-title">
              {{ firstName ? t('home.greeting', { name: firstName }) : t('home.title') }}
            </h1>
            <div class="home-page__progress" data-test="home-progress">
              <span class="home-page__progress-bars" aria-hidden="true">
                <span
                  v-for="game in GAME_KEYS"
                  :key="game"
                  class="home-page__progress-bar"
                  :class="[
                    gameThemeClass(game),
                    { 'home-page__progress-bar--done': statusOf(game) === 'completed' },
                  ]"
                />
              </span>
              <span>{{ t('home.progress', { done: doneCount, total: GAME_KEYS.length }) }}</span>
            </div>
          </div>
          <p class="home-page__subtitle">{{ t('home.subtitle') }}</p>
        </section>

        <section class="home-page__grid" :aria-label="t('home.title')">
          <article
            v-for="game in GAME_KEYS"
            :key="game"
            class="game-card"
            :class="gameThemeClass(game)"
            :data-test="`game-card-${game}`"
          >
            <div class="game-card__band">
              <span class="game-card__sticker" :style="{ rotate: TILT[game] }" aria-hidden="true">
                <i :class="GAME_ICONS[game]" />
                <span v-if="statusOf(game) === 'completed'" class="game-card__check">
                  <i class="pi pi-check" />
                </span>
              </span>
              <span
                v-if="statusLabel(game)"
                class="game-card__status"
                :data-test="`game-status-${game}`"
              >
                {{ statusLabel(game) }}
              </span>
            </div>

            <div class="game-card__body">
              <h2 class="game-card__title">
                <RouterLink
                  :to="`/games/${game}`"
                  class="game-card__title-link"
                  :data-test="`game-link-${game}`"
                >
                  {{ t(`home.games.${game}.title`) }}
                </RouterLink>
              </h2>
              <p class="game-card__description" :data-test="`game-description-${game}`">
                {{ t(`home.games.${game}.description`) }}
              </p>
              <div class="game-card__progress">
                <StreakBadge
                  v-if="streaks"
                  :count="streaks.games[game].current"
                  :data-test="`game-streak-${game}`"
                />
                <GameStatsPanel :game="game" />
              </div>

              <div class="game-card__actions">
                <RouterLink
                  :to="`/games/${game}`"
                  class="game-card__play"
                  :class="{ 'game-card__play--done': statusOf(game) === 'completed' }"
                  :data-test="`game-play-${game}`"
                >
                  {{ actionLabel(game) }}
                </RouterLink>
                <RouterLink
                  :to="`/games/${game}/practice`"
                  class="game-card__icon-link"
                  :data-test="`game-practice-${game}`"
                  :aria-label="practiceLocked ? t('home.practiceLocked') : t('home.practice')"
                  :title="practiceLocked ? t('home.practiceLocked') : t('home.practice')"
                >
                  <i :class="practiceLocked ? 'pi pi-lock' : 'pi pi-refresh'" aria-hidden="true" />
                </RouterLink>
                <RouterLink
                  :to="{ path: '/archive', query: { game } }"
                  class="game-card__icon-link"
                  :aria-label="t('home.archive')"
                  :title="t('home.archive')"
                  :data-test="`game-archive-${game}`"
                >
                  <i class="pi pi-history" aria-hidden="true" />
                </RouterLink>
              </div>
            </div>
          </article>
        </section>
      </div>

      <aside class="home-page__aside">
        <section v-if="streaks" class="dz-card streak-card" data-test="platform-streak">
          <h2 class="streak-card__label">{{ t('home.streak.title') }}</h2>
          <p class="streak-card__count">
            <span class="streak-card__number">{{ streaks.platform.current }}</span>
            <span class="streak-card__unit">
              {{ t('home.streak.days', streaks.platform.current) }}
            </span>
          </p>
          <p class="streak-card__best">
            {{
              t('common.streak.best', {
                days: t(
                  'common.streak.days',
                  { count: streaks.platform.best },
                  streaks.platform.best,
                ),
              })
            }}
          </p>
          <p class="streak-card__hint">{{ t('home.streak.hint') }}</p>
        </section>
        <LockedPage
          v-else-if="streaks === null"
          class="home-page__sign-in"
          variant="signIn"
          compact
          :message="t('common.streak.signIn')"
          data-test="streak-sign-in"
        />

        <RouterLink to="/leaderboards" class="dz-card home-page__link-card">
          <span class="home-page__link-icon" aria-hidden="true"><i class="pi pi-trophy" /></span>
          <span class="home-page__link-text">
            <strong>{{ t('header.leaderboards') }}</strong>
            <small>{{ t('home.leaderboardsHint') }}</small>
          </span>
          <i class="pi pi-angle-right" aria-hidden="true" />
        </RouterLink>
        <RouterLink to="/friends" class="dz-card home-page__link-card">
          <span class="home-page__link-icon" aria-hidden="true"><i class="pi pi-users" /></span>
          <span class="home-page__link-text">
            <strong>{{ t('header.friends') }}</strong>
            <small>{{ t('home.friendsHint') }}</small>
          </span>
          <i class="pi pi-angle-right" aria-hidden="true" />
        </RouterLink>
      </aside>
    </div>
  </main>
</template>

<style scoped>
.home-page {
  max-width: 80rem;
  margin: 0 auto;
  padding: 1rem 2rem 3rem;
  box-sizing: border-box;
}

.home-page__layout {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 2rem;
}

.home-page__main {
  flex: 999 1 35rem;
  min-width: 0;
}

.home-page__aside {
  flex: 1 1 18rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.home-page__date {
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 1.0625rem;
}

.home-page__heading {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin: 0.125rem 0 0.5rem;
}

.home-page__title {
  margin: 0;
  font-size: clamp(2rem, 5vw, 3.25rem);
  line-height: 1;
}

.home-page__progress {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  color: var(--dz-text-muted);
  font-weight: 600;
}

.home-page__progress-bars {
  display: flex;
  gap: 6px;
}

.home-page__progress-bar {
  width: 2.75rem;
  height: 0.875rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface);
  box-shadow: inset 0 0 0 2px var(--dz-border);
}

.home-page__progress-bar--done {
  background: var(--dz-game);
  box-shadow: inset 0 0 0 2px var(--dz-game);
}

.home-page__subtitle {
  margin: 0 0 1.5rem;
  color: var(--dz-text-muted);
}

.home-page__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(17.5rem, 1fr));
  gap: 1.375rem;
}

.game-card {
  display: flex;
  flex-direction: column;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
}

.game-card__band {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 6.5rem;
  margin: 10px 10px 0;
  padding: 0 1.125rem;
  border-radius: 20px;
  background: var(--dz-game);
}

.game-card__sticker {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 4.125rem;
  height: 4.125rem;
  border-radius: 18px;
  background: var(--dz-sticker);
  box-shadow: 0 4px 0 var(--dz-game-shadow);
  color: var(--dz-on-game);
  font-size: 1.875rem;
}

.game-card__check {
  position: absolute;
  top: -0.75rem;
  right: -0.625rem;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 1.875rem;
  height: 1.875rem;
  border-radius: 50%;
  background: var(--dz-sticker);
  box-shadow: var(--dz-shadow-badge);
  color: var(--dz-game-word-strong);
  font-size: 0.875rem;
  font-weight: 700;
}

.game-card__check .pi {
  font-weight: 700;
}

.game-card__status {
  padding: 0.375rem 0.75rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-sticker-glass);
  color: var(--dz-on-game);
  font-size: 0.875rem;
  font-weight: 600;
}

.game-card__body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 0.375rem;
  padding: 1rem 1.25rem 1.25rem;
}

.game-card__title {
  margin: 0;
  font-size: 1.625rem;
}

.game-card__title-link {
  color: var(--dz-text);
  text-decoration: none;
}

.game-card__title-link:hover {
  color: var(--dz-game-strong);
}

.game-card__description {
  flex: 1;
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 0.9375rem;
  line-height: 1.4;
}

.game-card__progress {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 0.5rem 0.75rem;
  margin-top: 0.25rem;
}

.game-card__actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.75rem;
}

.game-card__play {
  flex: 1;
  padding: 0.75rem 0;
  border-radius: var(--dz-radius-control);
  background: var(--dz-ink);
  box-shadow: 0 4px 0 var(--dz-ink-shadow);
  color: var(--dz-on-ink);
  font-weight: 600;
  text-align: center;
  text-decoration: none;
  transition: transform 0.1s;
}

.game-card__play:active {
  transform: translateY(3px);
  box-shadow: 0 1px 0 var(--dz-ink-shadow);
}

.game-card__play--done {
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-outline);
  color: var(--dz-text);
}

.game-card__play--done:active {
  box-shadow: var(--dz-shadow-outline);
}

.game-card__icon-link {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 2.875rem;
  height: 2.875rem;
  flex: none;
  border-radius: var(--dz-radius-control);
  box-shadow: var(--dz-shadow-outline);
  color: var(--dz-text-muted);
  text-decoration: none;
}

.game-card__icon-link:hover {
  background: var(--dz-surface-soft);
  color: var(--dz-text);
}

.streak-card {
  padding: 1.375rem 1.5rem;
}

.streak-card__label {
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 1rem;
  font-weight: 600;
}

.streak-card__count {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  margin: 0.125rem 0 0;
}

.streak-card__number {
  color: var(--dz-streak-strong);
  font-size: 3.5rem;
  font-weight: 700;
  line-height: 1;
}

.streak-card__unit {
  font-size: 1.25rem;
  font-weight: 600;
}

.streak-card__best,
.streak-card__hint {
  margin: 0.375rem 0 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
}

.streak-card__best {
  color: var(--dz-text);
  font-weight: 600;
}

.home-page__link-card {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.875rem 1rem;
  border-radius: 20px;
  color: var(--dz-text);
  text-decoration: none;
}

.home-page__link-card:hover {
  background: var(--dz-surface-soft);
}

.home-page__link-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 2.375rem;
  height: 2.375rem;
  border-radius: 12px;
  background: var(--dz-surface-soft);
  color: var(--dz-link);
}

.home-page__link-text {
  display: flex;
  flex: 1;
  flex-direction: column;
}

.home-page__link-text small {
  color: var(--dz-text-muted);
  font-size: 0.8125rem;
}

@media (max-width: 40rem) {
  .home-page {
    padding: 0.5rem 1.25rem 2rem;
  }

  .home-page__progress {
    flex: 1 1 100%;
  }

  .home-page__progress-bars {
    flex: 1;
  }

  .home-page__progress-bar {
    flex: 1;
    width: auto;
  }

  .game-card__band {
    height: 5rem;
  }

  .game-card__sticker {
    width: 3.5rem;
    height: 3.5rem;
    font-size: 1.5rem;
  }
}
</style>
