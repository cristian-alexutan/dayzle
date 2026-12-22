<!-- StreakBadge: a streak's length, "3 days", with a bolt. Faded while the streak is at 0. -->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

withDefaults(defineProps<{ count: number; size?: 'small' | 'large' }>(), { size: 'small' })

const { t } = useI18n()
</script>

<template>
  <span
    class="streak-badge"
    :class="[`streak-badge--${size}`, { 'streak-badge--none': count === 0 }]"
    data-test="streak-badge"
  >
    <i class="pi pi-bolt" aria-hidden="true" />
    <span>{{ t('common.streak.days', { count }, count) }}</span>
  </span>
</template>

<style scoped>
.streak-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  color: var(--dz-text);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.streak-badge .pi {
  color: var(--dz-streak);
}

.streak-badge--small {
  font-size: 0.875rem;
}

.streak-badge--large {
  font-size: 1.25rem;
}

.streak-badge--none {
  opacity: 0.6;
}
</style>
