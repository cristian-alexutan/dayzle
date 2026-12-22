<!--
  BadgeGrid: every badge on the profile page, each with what it is for. Earned badges show their
  level; the ones not earned yet are grayed out. A guest sees the "sign in" message instead.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import LockedPage from '@/shared/components/LockedPage.vue'

import { isSignedOutError, useBadgesQuery } from '../api/queries'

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

const { t } = useI18n()
const query = useBadgesQuery()
const signedOut = computed(() => isSignedOutError(query.error.value))
</script>

<template>
  <section class="badges" data-test="badge-grid">
    <h2 class="badges__title">{{ t('badges.title') }}</h2>

    <LockedPage v-if="signedOut" variant="signIn" :message="t('badges.signIn')" />
    <AppSpinner v-else-if="query.isPending.value" :aria-label="t('badges.loading')" />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('badges.errors.generic')"
      retryable
      @retry="query.refetch()"
    />
    <ul v-else class="badges__grid">
      <li
        v-for="badge in query.data.value"
        :key="badge.key"
        class="badge"
        :class="{ 'badge--locked': !badge.earned }"
        :data-test="`badge-${badge.key}`"
        :data-earned="badge.earned"
      >
        <span class="badge__icon" aria-hidden="true">
          <i :class="ICONS[badge.key] ?? 'pi pi-star'" />
        </span>
        <span class="badge__name">{{ t(`badges.items.${badge.key}.name`) }}</span>
        <span class="badge__rule" data-test="badge-rule">
          {{ t(`badges.items.${badge.key}.rule`) }}
        </span>
        <span
          v-if="badge.earned && badge.levels.length"
          class="badge__level"
          data-test="badge-level"
        >
          {{ t('badges.level', { level: badge.level }) }}
        </span>
        <span v-if="badge.earned && !badge.levels.length" class="badge__level">
          {{ t('badges.earned') }}
        </span>
        <span v-if="!badge.earned" class="badge__level badge__level--locked">
          <i class="pi pi-lock" aria-hidden="true" />
          {{ t('badges.notEarned') }}
        </span>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.badges {
  width: 100%;
}

.badges__title {
  margin: 0 0 0.875rem;
  color: var(--dz-text);
  font-size: 1.75rem;
  font-weight: 700;
}

.badges__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr));
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.badge {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
  padding: 1.125rem 0.875rem;
  border-radius: 22px;
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
  text-align: center;
}

.badge__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 3rem;
  height: 3rem;
  box-sizing: border-box;
  border: 3px solid var(--dz-sticker-edge);
  border-radius: 50%;
  background: var(--dz-game-logic);
  box-shadow: 0 3px 0 var(--dz-game-logic-shadow);
  color: var(--dz-on-game);
  font-size: 1.25rem;
}

.badge__name {
  font-weight: 700;
  color: var(--dz-text);
}

/* What the badge is for, then its level on a pill at the bottom. */
.badge__rule {
  flex: 1;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
  line-height: 1.35;
}

.badge__level {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  margin-top: 0.25rem;
  padding: 0.2rem 0.75rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface-soft);
  color: var(--dz-link);
  font-size: 0.8125rem;
  font-weight: 700;
}

.badge__level--locked {
  color: var(--dz-text-muted);
}

/* Not earned yet: the icon grayed out, the card faded. */
.badge--locked {
  opacity: 0.75;
}

.badge--locked .badge__icon {
  filter: grayscale(1);
  opacity: 0.6;
}
</style>
