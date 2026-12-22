<!-- LogicToolbar: the clock and mistakes, and the buttons to undo and clear. -->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import Timer from '@/shared/components/Timer.vue'

defineProps<{
  elapsedMs: number
  mistakes: number
  canUndo: boolean
  canClear: boolean
  /** Hides the undo and clear buttons once the game is over. */
  playing: boolean
}>()

defineEmits<{ undo: []; clear: [] }>()

const { t } = useI18n()
</script>

<template>
  <div class="logic-toolbar">
    <dl class="logic-toolbar__stats">
      <div class="logic-toolbar__stat">
        <dt>{{ t('common.time') }}</dt>
        <dd><Timer :ms="elapsedMs" data-test="time" /></dd>
      </div>
      <div class="logic-toolbar__stat" data-test="mistakes">
        <dt>{{ t('logic.mistakes') }}</dt>
        <dd>{{ mistakes }}</dd>
      </div>
    </dl>
    <div v-if="playing" class="logic-toolbar__actions">
      <AppButton
        icon="pi pi-undo"
        :label="t('logic.toolbar.undo')"
        severity="secondary"
        :disabled="!canUndo"
        data-test="undo"
        @click="$emit('undo')"
      />
      <AppButton
        icon="pi pi-eraser"
        :label="t('logic.toolbar.clear')"
        severity="secondary"
        :disabled="!canClear"
        data-test="clear"
        @click="$emit('clear')"
      />
    </div>
  </div>
</template>

<style scoped>
.logic-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem 1rem;
  width: min(100%, 28.75rem);
}

/* Time and mistakes on a white card, as label over a big number. */
.logic-toolbar__stats {
  display: flex;
  gap: 1.5rem;
  margin: 0;
  padding: 0.625rem 1.25rem;
  border-radius: 20px;
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-chip);
}

.logic-toolbar__stat dt {
  color: var(--dz-text-muted);
  font-size: 0.8125rem;
}

.logic-toolbar__stat dd {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
}

.logic-toolbar__stat :deep(.pi) {
  display: none;
}

.logic-toolbar__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.logic-toolbar__actions :deep(.p-button) {
  padding: 0.625rem 0.875rem;
  font-size: 0.9375rem;
}
</style>
