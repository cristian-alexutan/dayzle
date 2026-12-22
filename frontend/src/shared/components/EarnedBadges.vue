<!--
  EarnedBadges: the badges a finished game just earned, on the end-of-game screen. Shows nothing
  when it earned none. A guest can't earn badges, so `signedOut` shows the "sign in" message.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import LockedPage from './LockedPage.vue'

export interface EarnedBadge {
  key: string
  level: number
  /** The thresholds of a badge with levels; empty for a one-level badge. */
  levels: number[]
}

defineProps<{ badges: EarnedBadge[]; signedOut?: boolean }>()

const { t } = useI18n()

const ICONS: Record<string, string> = {
  streak: 'pi pi-bolt',
  regular: 'pi pi-calendar',
  completionist: 'pi pi-trophy',
  first_try: 'pi pi-star',
  perfect_quiz: 'pi pi-check-circle',
  flawless: 'pi pi-sun',
  on_target: 'pi pi-bullseye',
  bullseye: 'pi pi-map-marker',
}
</script>

<template>
  <LockedPage
    v-if="signedOut"
    variant="signIn"
    compact
    :message="t('badges.signInToEarn')"
    data-test="badges-sign-in"
  />
  <section v-else-if="badges.length" class="earned" data-test="earned-badges">
    <h2 class="earned__title">{{ t('badges.earnedTitle') }}</h2>
    <ul class="earned__list">
      <li
        v-for="badge in badges"
        :key="badge.key"
        class="earned__item"
        :data-test="`earned-${badge.key}`"
      >
        <span class="earned__icon" aria-hidden="true"
          ><i :class="ICONS[badge.key] ?? 'pi pi-star'"
        /></span>
        <span class="earned__name">{{ t(`badges.items.${badge.key}.name`) }}</span>
        <span v-if="badge.levels.length" class="earned__level">
          {{ t('badges.level', { level: badge.level }) }}
        </span>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.earned {
  width: 100%;
  margin-top: 1rem;
  text-align: center;
}

.earned__title {
  margin: 0 0 0.625rem;
  color: var(--dz-link);
  font-size: 0.8125rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.earned__list {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.625rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

/* Each badge is a small sticker: a round yellow icon and its name. */
.earned__item {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.375rem 1rem 0.375rem 0.375rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-chip);
  color: var(--dz-text);
  font-weight: 700;
}

.earned__icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 2rem;
  height: 2rem;
  border-radius: 50%;
  background: var(--dz-game-logic);
  color: var(--dz-on-game);
  rotate: -8deg;
}

.earned__level {
  color: var(--dz-link);
  font-size: 0.85rem;
  font-weight: 600;
}
</style>
