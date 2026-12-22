<!--
  HowToPlay: the "?" button at the top of a game and the dialog with its rules, the same rules
  as on the game's landing page. The landing page shows them before the game starts, so the
  dialog opens only from the button.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import type { GameKey } from '../games'
import AppButton from './AppButton.vue'
import AppDialog from './AppDialog.vue'
import GameActionButton from './GameActionButton.vue'
import GameRules from './GameRules.vue'

defineProps<{ game: GameKey }>()
/** Bind it so the game can pause its clock (or its keyboard) while the rules are open. */
const visible = defineModel<boolean>('visible', { default: false })

const { t } = useI18n()
</script>

<template>
  <GameActionButton
    icon="pi pi-question"
    :aria-label="t('common.howToPlay.title')"
    :title="t('common.howToPlay.title')"
    data-test="how-to-play"
    @click="visible = true"
  />
  <AppDialog
    v-model:visible="visible"
    :header="t('common.howToPlay.title')"
    size="rules"
    :game="game"
  >
    <div class="how-to-play" data-test="how-to-play-rules">
      <GameRules :game="game" />
      <AppButton
        class="how-to-play__close"
        :label="t('common.howToPlay.close')"
        data-test="how-to-play-close"
        @click="visible = false"
      />
    </div>
  </AppDialog>
</template>

<style scoped>
.how-to-play {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.how-to-play__close {
  align-self: center;
  margin-top: 0.5rem;
  padding-inline: 1.5rem;
}
</style>
