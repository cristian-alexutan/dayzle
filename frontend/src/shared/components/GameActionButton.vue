<!--
  GameActionButton: a button in a game's top row (hint, rules...): a small white sticker with an
  outline, whose icon takes the game's color on hover. Attributes and events (click, title,
  data-test...) pass straight through.
-->
<script setup lang="ts">
import AppButton from './AppButton.vue'

defineProps<{ icon: string; label?: string; loading?: boolean; disabled?: boolean }>()
</script>

<template>
  <AppButton
    class="game-action"
    :class="{ 'game-action--icon-only': !label }"
    :icon="icon"
    :label="label"
    :loading="loading"
    :disabled="disabled"
    severity="secondary"
    @mousedown.prevent
  />
</template>

<style scoped>
.game-action {
  height: 2.75rem;
  padding-inline: 0.9rem;
  border-radius: 14px;
  font-size: 0.95rem;
  font-weight: 600;
  gap: 0.4rem;
}

.game-action:not(:disabled):hover :deep(.p-button-icon) {
  color: var(--dz-game-strong, var(--dz-link));
}

.game-action--icon-only {
  width: 2.75rem;
  padding: 0;
}
</style>
