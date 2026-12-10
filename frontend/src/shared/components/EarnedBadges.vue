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
  text-align: center;
}

.earned__title {
  margin: 0 0 0.5rem;
  font-size: 1rem;
  font-weight: 700;
  color: var(--dz-text-muted);
}

.earned__list {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.earned__item {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.4rem 0.85rem;
  border-radius: 999px;
  background: var(--dz-accent);
  color: var(--dz-on-primary);
  font-weight: 700;
}

.earned__level {
  font-size: 0.85rem;
  opacity: 0.9;
}
</style>
