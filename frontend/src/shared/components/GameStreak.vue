<!--
  GameStreak: the end-of-game line with the player's current streak in the game just finished.
  Guests (`streak` null) are asked to sign in instead; nothing shows while it loads.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import SignInPrompt from './SignInPrompt.vue'
import StreakBadge from './StreakBadge.vue'

defineProps<{ streak: { current: number; best: number } | null | undefined }>()

const { t } = useI18n()
</script>

<template>
  <p v-if="streak !== undefined" class="game-streak" data-test="game-streak">
    <template v-if="streak">
      <span class="game-streak__label">{{ t('common.streak.current') }}</span>
      <StreakBadge :count="streak.current" />
    </template>
    <SignInPrompt v-else :message="t('common.streak.signIn')" />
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
