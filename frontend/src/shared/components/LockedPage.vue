<!--
  LockedPage: shown in place of a page or section the player's tier can't use. A guest sees
  "Sign in to see this" with a sign-in button; a user without a subscription sees "The archive is
  for subscribers" with a subscribe button that opens the profile's subscription. `message` replaces the default text, for example
  "Sign in to see your stats", and `compact` is the small version for use inside another page.
  The backend enforces access: this only explains why something is closed.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'

import AppButton from './AppButton.vue'
import AppCard from './AppCard.vue'

const props = defineProps<{
  variant: 'signIn' | 'subscribe'
  message?: string
  compact?: boolean
}>()

const { t } = useI18n()
const router = useRouter()
const route = useRoute()

function unlock() {
  if (props.variant === 'signIn') {
    router.push({ path: '/login', query: { next: route.fullPath } })
  } else {
    router.push({ path: '/profile', query: { section: 'subscription' } })
  }
}
</script>

<template>
  <AppCard
    class="locked-page"
    :class="{ 'locked-page--compact': compact }"
    :data-test="`locked-${variant}`"
  >
    <template #content>
      <div class="locked-page__body">
        <span class="locked-page__icon" aria-hidden="true"><i class="pi pi-lock" /></span>
        <p class="locked-page__message" data-test="locked-message">
          {{ message ?? t(`common.locked.${variant}.message`) }}
        </p>
        <AppButton
          :label="t(`common.locked.${variant}.button`)"
          :icon="variant === 'signIn' ? 'pi pi-sign-in' : 'pi pi-star'"
          data-test="locked-button"
          @click="unlock"
        />
      </div>
    </template>
  </AppCard>
</template>

<style scoped>
.locked-page {
  width: 100%;
  background: var(--dz-surface);
}

.locked-page__body {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.85rem;
  text-align: center;
}

.locked-page__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 3.5rem;
  height: 3.5rem;
  border-radius: 18px;
  background: var(--dz-surface-soft);
  color: var(--dz-link);
  font-size: 1.375rem;
  rotate: -4deg;
}

.locked-page__icon .pi {
  font-size: inherit;
}

.locked-page__message {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--dz-text);
}

.locked-page--compact .locked-page__body {
  flex-direction: row;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.6rem;
}

.locked-page--compact .locked-page__icon {
  width: 2rem;
  height: 2rem;
  font-size: 1rem;
}

.locked-page--compact .locked-page__message {
  font-size: 0.95rem;
}
</style>
