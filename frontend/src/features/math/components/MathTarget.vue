<!-- MathTarget: the number to reach, shown large at the top of the board. -->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

defineProps<{ target: number }>()

const { t } = useI18n()
</script>

<template>
  <section class="math-target" :aria-label="t('math.targetLabel', { target })" data-test="target">
    <span class="math-target__label" aria-hidden="true">
      <i class="pi pi-bullseye" />
      {{ t('math.target') }}
    </span>
    <span class="math-target__value" aria-hidden="true">{{ target }}</span>
  </section>
</template>

<style scoped>
.math-target {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  width: 100%;
}

.math-target__label {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--dz-text-muted);
  font-size: 0.9375rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

/* The target is the biggest sticker on the page, tilted a little. */
.math-target__value {
  padding: 0.25rem 2.5rem;
  border: 5px solid var(--dz-sticker-edge);
  border-radius: 32px;
  background: var(--dz-game);
  box-shadow:
    0 8px 0 var(--dz-game-shadow),
    var(--dz-shadow-lift);
  color: var(--dz-on-game);
  font-size: clamp(3.5rem, 14vw, 5.25rem);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
  rotate: -2deg;
}
</style>
