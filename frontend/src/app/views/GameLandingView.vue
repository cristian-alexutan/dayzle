<!--
  GameLandingView: a game's landing page, opened from its card on the home page. It shows the
  game's rules, Start (Continue while the game is in progress, or today's result and the time
  to the next puzzle once it is finished) and Practice (for subscribers and admins).
-->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { useSessionQuery, type UserProfile } from '@/features/auth'
import AppCard from '@/shared/components/AppCard.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import GameRules from '@/shared/components/GameRules.vue'
import { GAME_ICONS, type GameKey } from '@/shared/games'
import { formatDuration } from '@/shared/utils/formatDuration'

import { useDailyStatusQuery, type DailyStatus } from '../api/dailyStatus'

const props = defineProps<{ game: GameKey }>()

const { t, locale } = useI18n()

const status = useDailyStatusQuery(() => props.game)
const daily = computed(() => status.data.value)
const completed = computed(() => daily.value?.status === 'completed')

// Access tiers (`tier` on the profile) come with the subscription work; until the backend sends
// them, nobody counts as a subscriber and Practice stays locked.
type ProfileWithTier = UserProfile & { tier?: 'user' | 'subscriber' | 'admin' }
const session = useSessionQuery()
const canPractice = computed(() => {
  const tier = (session.data.value?.user as ProfileWithTier | null | undefined)?.tier
  return tier === 'subscriber' || tier === 'admin'
})

const playPath = computed(() => `/games/${props.game}/play`)
const practicePath = computed(() => `/games/${props.game}/practice`)

/** The best score of the games scored out of a fixed maximum. */
const MAX_SCORE: Partial<Record<GameKey, number>> = { math: 1000, trivia: 5, geo: 5000 }
const WORD_TRIES = 6
/** Trivia stores half points (a hinted answer is worth half a point). */
const TRIVIA_SCALE = 2

function resultLines(game: GameKey, result: DailyStatus): string[] {
  const lines: string[] = []
  if (game === 'word') {
    lines.push(
      result.solved && result.guesses
        ? t('landing.result.tries', { count: result.guesses, max: WORD_TRIES })
        : t('landing.result.notSolved'),
    )
  } else {
    lines.push(result.solved ? t('landing.result.solved') : t('landing.result.notSolved'))
    const raw = result.score ?? 0
    const score = (game === 'trivia' ? raw / TRIVIA_SCALE : raw).toLocaleString(locale.value)
    const max = MAX_SCORE[game]
    lines.push(
      max === undefined
        ? t('landing.result.points', { score })
        : t('landing.result.pointsOf', { score, max: max.toLocaleString(locale.value) }),
    )
  }
  if (result.duration_ms !== null) {
    lines.push(t('landing.result.time', { time: formatDuration(result.duration_ms) }))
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
  <main class="game-landing" :data-test="`landing-${game}`">
    <RouterLink to="/" class="game-landing__back" data-test="landing-back">
      <i class="pi pi-arrow-left" aria-hidden="true" />
      <span>{{ t('landing.back') }}</span>
    </RouterLink>

    <header class="game-landing__header">
      <span class="game-landing__icon" aria-hidden="true"><i :class="GAME_ICONS[game]" /></span>
      <h1 class="game-landing__title" data-test="landing-title">
        {{ t(`home.games.${game}.title`) }}
      </h1>
      <p class="game-landing__description">{{ t(`home.games.${game}.description`) }}</p>
    </header>

    <section class="game-landing__actions" aria-live="polite">
      <AppSpinner v-if="status.isPending.value" :aria-label="t('landing.loading')" />
      <div v-else-if="completed && daily" class="game-landing__done" data-test="landing-result">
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
          <i class="pi pi-play" aria-hidden="true" />
          <span>
            {{ daily?.status === 'in_progress' ? t('landing.continue') : t('landing.start') }}
          </span>
        </RouterLink>
        <AppMessage
          v-if="status.isError.value"
          severity="secondary"
          size="small"
          data-test="landing-status-error"
        >
          {{ t('landing.statusError') }}
        </AppMessage>
      </template>

      <RouterLink
        v-if="canPractice"
        :to="practicePath"
        class="game-landing__practice"
        data-test="landing-practice"
      >
        <i class="pi pi-refresh" aria-hidden="true" />
        <span>{{ t('landing.practice') }}</span>
      </RouterLink>
      <div v-else class="game-landing__practice-locked" data-test="landing-practice-locked">
        <span
          class="game-landing__practice game-landing__practice--locked"
          role="link"
          aria-disabled="true"
        >
          <i class="pi pi-lock" aria-hidden="true" />
          <span>{{ t('landing.practice') }}</span>
        </span>
        <small>{{ t('landing.practiceLocked') }}</small>
      </div>
    </section>

    <AppCard class="game-landing__rules">
      <template #title>{{ t('landing.rulesTitle') }}</template>
      <template #content><GameRules :game="game" /></template>
    </AppCard>
  </main>
</template>

<style scoped>
.game-landing {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  max-width: 32rem;
  margin: 0 auto;
  padding: 1rem 1rem 3rem;
}

.game-landing__back {
  display: inline-flex;
  align-self: flex-start;
  align-items: center;
  gap: 0.4rem;
  color: var(--dz-text-muted);
  font-weight: 600;
  text-decoration: none;
}

.game-landing__back:hover {
  color: var(--dz-text);
}

.game-landing__header {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  text-align: center;
}

.game-landing__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 3.5rem;
  height: 3.5rem;
  border-radius: 1rem;
  background: var(--dz-primary);
  color: var(--dz-on-primary);
  font-size: 1.6rem;
}

.game-landing__title {
  margin: 0;
  font-size: 2rem;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.game-landing__description {
  margin: 0;
  color: var(--dz-text-muted);
  line-height: 1.5;
}

.game-landing__actions {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}

.game-landing__start,
.game-landing__practice {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  width: min(100%, 16rem);
  padding: 0.75rem 1.25rem;
  border-radius: 9999px;
  font-size: 1.05rem;
  font-weight: 700;
  text-decoration: none;
}

.game-landing__start {
  background: var(--dz-primary);
  color: var(--dz-on-primary);
  transition: background-color 0.15s ease;
}

.game-landing__start:hover {
  background: var(--dz-primary-strong);
}

.game-landing__practice {
  border: 1px solid var(--dz-border-strong);
  color: var(--dz-text);
}

.game-landing__practice:hover {
  border-color: var(--dz-primary-strong);
}

.game-landing__practice-locked {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
  width: 100%;
  color: var(--dz-text-muted);
}

.game-landing__practice--locked,
.game-landing__practice--locked:hover {
  border-color: var(--dz-border);
  color: var(--dz-text-muted);
  cursor: not-allowed;
  opacity: 0.7;
}

.game-landing__done {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  width: 100%;
  padding: 1rem;
  border: 1px solid var(--dz-border);
  border-radius: 1rem;
  background: var(--dz-surface);
  text-align: center;
}

.game-landing__done p {
  margin: 0;
}

.game-landing__done-title {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  margin-bottom: 0.25rem !important;
  color: var(--dz-primary-strong);
  font-weight: 700;
}

.game-landing__result-line {
  color: var(--dz-text-muted);
}

.game-landing__result-line--main {
  color: var(--dz-text);
  font-size: 1.2rem;
  font-weight: 700;
}

.game-landing__next {
  margin-top: 0.5rem !important;
}

.game-landing__countdown {
  font-variant-numeric: tabular-nums;
}
</style>
