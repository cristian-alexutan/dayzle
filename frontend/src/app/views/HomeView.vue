<!--
  HomeView: Landing page displaying cards for the five daily puzzle games, with the player's
  daily streak, each game's streak and a panel with each game's stats (guests are asked to
  sign in instead).
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { useStreaksQuery } from '@/api/stats'
import { useSessionQuery } from '@/features/auth'
import { GameStatsPanel } from '@/features/stats'
import AppCard from '@/shared/components/AppCard.vue'
import LockedPage from '@/shared/components/LockedPage.vue'
import StreakBadge from '@/shared/components/StreakBadge.vue'

interface GameItem {
  key: 'word' | 'logic' | 'math' | 'trivia' | 'geo'
  path: string
  icon: string
  practicePath?: string
}

const GAMES: readonly GameItem[] = [
  {
    key: 'word',
    path: '/games/word',
    icon: 'pi pi-align-left',
    practicePath: '/games/word/practice',
  },
  {
    key: 'logic',
    path: '/games/logic',
    icon: 'pi pi-sun',
    practicePath: '/games/logic/practice',
  },
  {
    key: 'math',
    path: '/games/math',
    icon: 'pi pi-calculator',
    practicePath: '/games/math/practice',
  },
  {
    key: 'trivia',
    path: '/games/trivia',
    icon: 'pi pi-question-circle',
    practicePath: '/games/trivia/practice',
  },
  {
    key: 'geo',
    path: '/games/geo',
    icon: 'pi pi-map-marker',
    practicePath: '/games/geo/practice',
  },
]

const { t } = useI18n()
const session = useSessionQuery()
/** The player's streaks: null for a guest, undefined while loading or when they can't load. */
const streaksQuery = useStreaksQuery()
const streaks = computed(() => streaksQuery.data.value)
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
</script>

<template>
  <main class="home-page" data-test="home-page">
    <section class="home-page__hero">
      <h1 class="home-page__title" data-test="home-title">{{ t('home.title') }}</h1>
      <p class="home-page__subtitle">{{ t('home.subtitle') }}</p>
      <p v-if="streaks" class="home-page__streak" data-test="platform-streak">
        <span>{{ t('common.streak.platform') }}</span>
        <StreakBadge :count="streaks.platform.current" size="large" />
      </p>
      <LockedPage
        v-else-if="streaks === null"
        class="home-page__sign-in"
        variant="signIn"
        compact
        :message="t('common.streak.signIn')"
        data-test="streak-sign-in"
      />
    </section>

    <section class="home-page__grid" :aria-label="t('home.title')">
      <AppCard
        v-for="game in GAMES"
        :key="game.key"
        class="game-card"
        :data-test="`game-card-${game.key}`"
      >
        <template #title>
          <div class="game-card__header">
            <span class="game-card__icon" aria-hidden="true">
              <i :class="game.icon" />
            </span>
            <RouterLink
              :to="game.path"
              class="game-card__title-link"
              :data-test="`game-link-${game.key}`"
            >
              {{ t(`home.games.${game.key}.title`) }}
            </RouterLink>
          </div>
        </template>

        <template #content>
          <p class="game-card__description" :data-test="`game-description-${game.key}`">
            {{ t(`home.games.${game.key}.description`) }}
          </p>
          <div class="game-card__progress">
            <StreakBadge
              v-if="streaks"
              :count="streaks.games[game.key].current"
              :data-test="`game-streak-${game.key}`"
            />
            <GameStatsPanel :game="game.key" />
          </div>
        </template>

        <template #footer>
          <div class="game-card__footer">
            <RouterLink
              :to="{ path: '/archive', query: { game: game.key } }"
              class="game-card__archive-link"
              :data-test="`game-archive-${game.key}`"
            >
              <i class="pi pi-history" aria-hidden="true" />
              <span>{{ t('home.archive') }}</span>
            </RouterLink>
            <div class="game-card__actions">
              <RouterLink
                v-if="game.practicePath"
                :to="game.practicePath"
                class="game-card__practice-link"
                :data-test="`game-practice-${game.key}`"
                :aria-label="practiceLocked ? t('home.practiceLocked') : undefined"
                :title="practiceLocked ? t('home.practiceLocked') : undefined"
              >
                <i :class="practiceLocked ? 'pi pi-lock' : 'pi pi-refresh'" aria-hidden="true" />
                <span>{{ t('home.practice') }}</span>
              </RouterLink>
              <RouterLink
                :to="game.path"
                class="game-card__play-link"
                :data-test="`game-play-${game.key}`"
              >
                <i class="pi pi-play" aria-hidden="true" />
                <span>{{ t('home.play') }}</span>
              </RouterLink>
            </div>
          </div>
        </template>
      </AppCard>
    </section>
  </main>
</template>

<style scoped>
.home-page {
  display: flex;
  flex-direction: column;
  gap: 2rem;
  max-width: 64rem;
  margin: 0 auto;
  padding: 1.5rem 1rem 3rem;
}

.home-page__hero {
  text-align: center;
}

.home-page__title {
  margin: 0 0 0.5rem;
  font-size: 2.25rem;
  font-weight: 800;
  letter-spacing: 0.01em;
  color: var(--dz-text);
}

.home-page__subtitle {
  margin: 0 auto;
  max-width: 36rem;
  font-size: 1.05rem;
  color: var(--dz-text-muted);
}

.home-page__streak {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  margin: 1rem 0 0;
  color: var(--dz-text-muted);
}

.home-page__sign-in {
  max-width: 24rem;
  margin: 1rem auto 0;
}

.home-page__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(17.5rem, 1fr));
  gap: 1.25rem;
}

.game-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  border: 1px solid var(--dz-border);
  border-top: 3px solid var(--dz-accent);
  background: var(--dz-surface);
  transition:
    transform 0.15s ease,
    border-color 0.15s ease;
}

.game-card :deep(.p-card-body) {
  display: flex;
  flex-direction: column;
  flex: 1;
}

.game-card :deep(.p-card-content) {
  flex: 1;
}

.game-card:hover {
  transform: translateY(-2px);
  border-color: var(--dz-accent-strong);
}

.game-card__header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.game-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 0.75rem;
  background: var(--dz-accent);
  color: var(--dz-on-accent);
  font-size: 1.2rem;
  flex-shrink: 0;
}

.game-card__title-link {
  color: var(--dz-text);
  text-decoration: none;
  font-size: 1.25rem;
  font-weight: 700;
}

.game-card__title-link:hover {
  color: var(--dz-accent-strong);
  text-decoration: underline;
}

.game-card__description {
  margin: 0;
  color: var(--dz-text-muted);
  line-height: 1.5;
}

.game-card__progress {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 0.5rem 0.75rem;
  margin-top: 0.75rem;
}

.game-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding-top: 0.25rem;
}

.game-card__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 0.5rem;
}

.game-card__archive-link {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--dz-text-muted);
  font-size: 0.9rem;
  font-weight: 600;
  text-decoration: none;
}

.game-card__archive-link:hover {
  color: var(--dz-text);
}

.game-card__play-link {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
  border-radius: 9999px;
  background: var(--dz-primary);
  color: var(--dz-on-primary);
  font-size: 0.95rem;
  font-weight: 700;
  text-decoration: none;
  transition: background-color 0.15s ease;
}

.game-card__practice-link {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
  border: 1px solid var(--dz-border-strong);
  border-radius: 9999px;
  color: var(--dz-text);
  font-size: 0.95rem;
  font-weight: 700;
  text-decoration: none;
}

.game-card__practice-link:hover {
  border-color: var(--dz-primary-strong);
}

.game-card__play-link:hover {
  background: var(--dz-primary-strong);
}
</style>
