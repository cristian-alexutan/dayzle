<!--
  GameLandingView: a game's landing page, opened from its card on the home page. A big sticker
  in the game's color with its name, today's date, Start (Continue while the game is in
  progress, or today's result and the time to the next puzzle once it is finished), Practice and
  the game's archive (both for subscribers and admins; a game without practice shows it grayed out,
  with a tooltip saying so); under it the player's stats, beside it the rules.
-->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { useSessionQuery } from '@/features/auth'
import { GameStatsTiles } from '@/features/stats'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import GameRules from '@/shared/components/GameRules.vue'
import { GAME_ICONS, gameThemeClass, hasPractice, type GameKey } from '@/shared/games'
import { formatDuration } from '@/shared/utils/formatDuration'

import { dailyResult, useDailyStatusQuery, WORD_TRIES, type DailyStatus } from '../api/dailyStatus'

const props = defineProps<{ game: GameKey }>()

const { t, locale } = useI18n()

const status = useDailyStatusQuery(() => props.game)
const daily = computed(() => status.data.value)
const completed = computed(() => daily.value?.status === 'completed')

// Practice and the archive are for subscribers and admins; guests (no profile) and normal users see it locked.
const session = useSessionQuery()
const canPractice = computed(() => {
  const tier = session.data.value?.user?.tier
  return tier === 'subscriber' || tier === 'admin'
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

const practiceExists = computed(() => hasPractice(props.game))
const lockedNote = computed(() =>
  practiceExists.value ? t('landing.subscribersOnly') : t('landing.archiveSubscribersOnly'),
)

const playPath = computed(() => `/games/${props.game}/play`)
const practicePath = computed(() => `/games/${props.game}/practice`)
const archivePath = computed(() => ({ path: '/archive', query: { game: props.game } }))

function resultLines(game: GameKey, day: DailyStatus): string[] {
  const result = dailyResult(game, day)
  const lines: string[] = []
  if (result.outcome === 'gaveUp') {
    lines.push(t('landing.result.gaveUp'))
  } else if (game === 'word') {
    lines.push(
      result.tries
        ? t('landing.result.tries', { count: result.tries, max: WORD_TRIES })
        : t('landing.result.notSolved'),
    )
  } else {
    lines.push(t(`landing.result.${result.outcome}`))
  }
  if (result.score !== null) {
    const score = result.score.toLocaleString(locale.value)
    lines.push(
      result.max === null
        ? t('landing.result.points', { score }, result.score)
        : t('landing.result.pointsOf', { score, max: result.max.toLocaleString(locale.value) }),
    )
  }
  if (day.duration_ms !== null) {
    lines.push(t('landing.result.time', { time: formatDuration(day.duration_ms) }))
  }
  return lines
}

const result = computed(() =>
  daily.value && completed.value ? resultLines(props.game, daily.value) : [],
)

// Time to the next puzzle, counted down every second. At zero the new day's status is loaded.
const now = ref(Date.now())
let ticker: ReturnType<typeof setInterval> | undefined
const msToNext = computed(() =>
  daily.value ? Math.max(0, Date.parse(daily.value.next_puzzle_at) - now.value) : 0,
)

watch(
  completed,
  (isCompleted) => {
    clearInterval(ticker)
    if (!isCompleted) return
    now.value = Date.now()
    ticker = setInterval(() => (now.value = Date.now()), 1000)
  },
  { immediate: true },
)

watch(msToNext, (ms, before) => {
  if (completed.value && ms === 0 && before !== 0) status.refetch()
})

onBeforeUnmount(() => clearInterval(ticker))
</script>

<template>
  <main class="game-landing" :class="gameThemeClass(game)" :data-test="`landing-${game}`">
    <RouterLink to="/" class="game-landing__back" data-test="landing-back">
      <i class="pi pi-arrow-left" aria-hidden="true" />
      <span>{{ t('landing.back') }}</span>
    </RouterLink>

    <div class="game-landing__layout">
      <div class="game-landing__main">
        <section class="game-landing__hero">
          <i :class="GAME_ICONS[game]" class="game-landing__watermark" aria-hidden="true" />
          <span class="game-landing__icon" aria-hidden="true"><i :class="GAME_ICONS[game]" /></span>
          <h1 class="game-landing__title" data-test="landing-title">
            {{ t(`home.games.${game}.title`) }}
          </h1>
          <p class="game-landing__date">{{ today }}</p>
          <p class="game-landing__description">{{ t(`home.games.${game}.description`) }}</p>

          <div class="game-landing__actions" aria-live="polite">
            <AppSpinner v-if="status.isPending.value" :aria-label="t('landing.loading')" />
            <div
              v-else-if="completed && daily"
              class="game-landing__done"
              data-test="landing-result"
            >
              <p class="game-landing__done-title">
                <i class="pi pi-check-circle" aria-hidden="true" />
                {{ t('landing.played') }}
              </p>
              <p
                v-for="(line, index) in result"
                :key="index"
                class="game-landing__result-line"
                :class="{ 'game-landing__result-line--main': index === 0 }"
              >
                {{ line }}
              </p>
              <p class="game-landing__next" data-test="landing-next">
                <template v-if="msToNext > 0">
                  {{ t('landing.nextIn') }}
                  <strong class="game-landing__countdown">{{ formatDuration(msToNext) }}</strong>
                </template>
                <template v-else>{{ t('landing.newPuzzle') }}</template>
              </p>
            </div>
            <template v-else>
              <!-- With the status unknown (an error) the game itself says where the player is. -->
              <RouterLink :to="playPath" class="game-landing__start" data-test="landing-start">
                {{ daily?.status === 'in_progress' ? t('landing.continue') : t('landing.start') }}
              </RouterLink>
            </template>

            <!-- Without access they still open, on the page that says how to sign in or subscribe. -->
            <div
              class="game-landing__extras-box"
              :data-test="canPractice ? undefined : 'landing-practice-locked'"
            >
              <div class="game-landing__extras">
                <RouterLink
                  v-if="practiceExists"
                  :to="practicePath"
                  class="game-landing__extra"
                  :class="{ 'game-landing__extra--locked': !canPractice }"
                  :aria-describedby="canPractice ? undefined : 'landing-locked-note'"
                  data-test="landing-practice"
                >
                  <i :class="canPractice ? 'pi pi-refresh' : 'pi pi-lock'" aria-hidden="true" />
                  <span>{{ t('landing.practice') }}</span>
                </RouterLink>
                <span v-else class="game-landing__unavailable">
                  <button
                    type="button"
                    class="game-landing__extra game-landing__extra--unavailable"
                    aria-disabled="true"
                    aria-describedby="landing-no-practice"
                    data-test="landing-practice-unavailable"
                  >
                    <i class="pi pi-refresh" aria-hidden="true" />
                    <span>{{ t('landing.practice') }}</span>
                  </button>
                  <span id="landing-no-practice" role="tooltip" class="game-landing__tooltip">
                    {{ t('landing.noPractice') }}
                  </span>
                </span>
                <RouterLink
                  :to="archivePath"
                  class="game-landing__extra"
                  :class="{ 'game-landing__extra--locked': !canPractice }"
                  :aria-describedby="canPractice ? undefined : 'landing-locked-note'"
                  data-test="landing-archive"
                >
                  <i :class="canPractice ? 'pi pi-calendar' : 'pi pi-lock'" aria-hidden="true" />
                  <span>{{ t('landing.archive') }}</span>
                </RouterLink>
              </div>
              <small v-if="!canPractice" id="landing-locked-note">{{ lockedNote }}</small>
            </div>
          </div>
          <AppMessage
            v-if="status.isError.value"
            class="game-landing__error"
            severity="secondary"
            size="small"
            data-test="landing-status-error"
          >
            {{ t('landing.statusError') }}
          </AppMessage>
        </section>

        <GameStatsTiles :game="game" />
      </div>

      <section class="dz-card game-landing__rules" :aria-labelledby="`rules-title-${game}`">
        <h2 :id="`rules-title-${game}`" class="game-landing__rules-title">
          {{ t('landing.rulesTitle') }}
        </h2>
        <GameRules :game="game" />
      </section>
    </div>
  </main>
</template>

<style scoped>
.game-landing {
  max-width: 80rem;
  margin: 0 auto;
  padding: 0.5rem 2rem 3rem;
  box-sizing: border-box;
}

.game-landing__back {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  color: var(--dz-text-muted);
  font-size: 0.9375rem;
  font-weight: 600;
  text-decoration: none;
}

.game-landing__back:hover {
  color: var(--dz-text);
}

.game-landing__layout {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 2rem;
  margin-top: 1.125rem;
}

.game-landing__main {
  display: flex;
  flex: 1 1 28rem;
  flex-direction: column;
  gap: 1.375rem;
  min-width: 0;
}

.game-landing__hero {
  position: relative;
  overflow: hidden;
  padding: 2rem 2.125rem;
  border: 5px solid var(--dz-sticker-edge);
  border-radius: 36px;
  background: var(--dz-game);
  box-shadow:
    0 10px 0 var(--dz-game-shadow),
    var(--dz-shadow-lift);
  color: var(--dz-on-game);
}

/* The game's icon, big and faint, in the sticker's corner. */
.game-landing__watermark {
  position: absolute;
  top: -1.5rem;
  right: -1.5rem;
  font-size: 13rem;
  opacity: 0.12;
  rotate: 12deg;
}

.game-landing__icon {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 4.5rem;
  height: 4.5rem;
  border-radius: 20px;
  background: var(--dz-sticker);
  box-shadow: 0 4px 0 var(--dz-game-shadow);
  font-size: 2rem;
  rotate: -6deg;
}

.game-landing__icon .pi {
  font-size: inherit;
}

.game-landing__title {
  position: relative;
  margin: 1.125rem 0 0.25rem;
  font-size: clamp(2.5rem, 6vw, 3.75rem);
  line-height: 1;
}

.game-landing__date {
  position: relative;
  margin: 0;
  font-weight: 600;
  opacity: 0.8;
}

.game-landing__description {
  position: relative;
  max-width: 27.5rem;
  margin: 0.875rem 0 1.5rem;
  font-size: 1.1875rem;
  line-height: 1.4;
}

.game-landing__actions {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

.game-landing__start,
.game-landing__extra {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.9375rem 1.875rem;
  border-radius: var(--dz-radius-pill);
  font-size: 1.125rem;
  font-weight: 600;
  text-decoration: none;
  transition: transform 0.1s;
}

.game-landing__start {
  background: var(--dz-game-button);
  box-shadow: 0 5px 0 var(--dz-game-button-shadow);
  color: var(--dz-on-game-button);
}

.game-landing__extra {
  background: var(--dz-sticker);
  box-shadow: 0 5px 0 var(--dz-game-shadow);
  color: var(--dz-on-game);
}

.game-landing__start:active,
.game-landing__extra:active {
  transform: translateY(3px);
}

.game-landing__extras {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.game-landing__extras-box {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.game-landing__extra--locked {
  opacity: 0.75;
}

/* Practice in a game that has none: grayed out, with a tooltip on hover and keyboard focus. */
.game-landing__unavailable {
  position: relative;
  display: inline-flex;
}

.game-landing__extra--unavailable {
  border: none;
  background: var(--dz-surface-soft);
  box-shadow: none;
  color: var(--dz-text-muted);
  font-family: inherit;
  cursor: not-allowed;
}

.game-landing__extra--unavailable:active {
  transform: none;
}

.game-landing__tooltip {
  position: absolute;
  bottom: calc(100% + 0.5rem);
  left: 50%;
  z-index: 1;
  width: max-content;
  max-width: 16rem;
  padding: 0.5rem 0.75rem;
  border-radius: var(--dz-radius-control);
  background: var(--dz-ink);
  color: var(--dz-on-ink);
  font-size: 0.875rem;
  font-weight: 600;
  text-align: center;
  opacity: 0;
  pointer-events: none;
  transform: translate(-50%, 0.25rem);
  transition:
    opacity 0.15s,
    transform 0.15s;
}

.game-landing__unavailable:hover .game-landing__tooltip,
.game-landing__unavailable:focus-within .game-landing__tooltip {
  opacity: 1;
  transform: translate(-50%, 0);
}

@media (prefers-reduced-motion: reduce) {
  .game-landing__tooltip {
    transition: none;
  }
}

.game-landing__extras-box small {
  padding-left: 1rem;
  font-size: 0.8125rem;
  font-weight: 600;
}

.game-landing__done {
  display: flex;
  flex: 1 1 100%;
  flex-direction: column;
  gap: 0.25rem;
  padding: 1rem 1.25rem;
  border-radius: 22px;
  background: var(--dz-sticker-glass);
}

.game-landing__done p {
  margin: 0;
}

.game-landing__done-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 1.125rem;
  font-weight: 700;
}

.game-landing__result-line--main {
  font-size: 1.375rem;
  font-weight: 700;
}

.game-landing__next {
  margin-top: 0.25rem !important;
  font-weight: 600;
}

.game-landing__countdown {
  font-variant-numeric: tabular-nums;
}

.game-landing__error {
  position: relative;
  margin-top: 0.75rem;
}

.game-landing__rules {
  flex: 1 1 26rem;
  min-width: 0;
  padding: 1.625rem 1.875rem 1.875rem;
}

.game-landing__rules-title {
  margin: 0 0 1.125rem;
  font-size: 1.875rem;
}

@media (max-width: 40rem) {
  .game-landing {
    padding: 0.25rem 1.25rem 2rem;
  }

  .game-landing__hero {
    padding: 1.5rem;
    border-radius: 30px;
  }

  .game-landing__start,
  .game-landing__extras,
  .game-landing__extras-box,
  .game-landing__extra,
  .game-landing__unavailable {
    flex: 1 1 auto;
  }

  .game-landing__rules {
    padding: 1.375rem;
  }
}
</style>
