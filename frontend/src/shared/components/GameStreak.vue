<!--
  GameStreak: the end-of-game line with the player's current streak in the game just finished.
  Nothing shows for a guest (`streak` null: the badges below already ask them to sign in) or
  while it loads.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import StreakBadge from './StreakBadge.vue'

defineProps<{ streak: { current: number; best: number } | null | undefined }>()

const { t } = useI18n()
</script>

<template>
  <p v-if="streak" class="game-streak" data-test="game-streak">
    <span class="game-streak__label">{{ t('common.streak.current') }}</span>
    <StreakBadge :count="streak.current" />
  </p>
</template>

<style scoped>
.game-streak {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  margin: 0.75rem 0 0;
}

.game-streak__label {
  color: var(--dz-text-muted);
}
</style>
