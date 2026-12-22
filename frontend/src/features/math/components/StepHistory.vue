<!-- StepHistory: the steps the server saved, numbered, with how many are left. -->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import type { PlayedStep } from '../types'
import StepList from './StepList.vue'

defineProps<{ steps: PlayedStep[]; maxSteps: number }>()

const { t } = useI18n()
</script>

<template>
  <section class="step-history" data-test="history">
    <h2 class="step-history__heading">
      <span>{{ t('math.history.title') }}</span>
      <span class="step-history__count" data-test="history-count">
        {{ t('math.history.count', { count: steps.length, max: maxSteps }) }}
      </span>
    </h2>
    <StepList v-if="steps.length" :steps="steps" />
    <p v-else class="step-history__empty" data-test="history-empty">
      {{ t('math.history.empty') }}
    </p>
  </section>
</template>

<style scoped>
.step-history {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  width: 100%;
  box-sizing: border-box;
  padding: 1.125rem 1.25rem;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
}

.step-history__heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem;
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.step-history__count {
  color: var(--dz-text-muted);
  font-size: 0.8125rem;
  letter-spacing: 0;
  text-transform: none;
}

.step-history__empty {
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 0.9rem;
}
</style>
