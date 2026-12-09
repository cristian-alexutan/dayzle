<!--
  NewGameConfirm: asks before a practice game in progress is dropped for a new one. It only asks:
  the game starts the new one when it gets `confirm`.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import AppButton from './AppButton.vue'
import AppDialog from './AppDialog.vue'

const emit = defineEmits<{ confirm: [] }>()
const visible = defineModel<boolean>('visible', { default: false })

const { t } = useI18n()

function confirm() {
  visible.value = false
  emit('confirm')
}
</script>

<template>
  <AppDialog v-model:visible="visible" :header="t('common.newGame.title')" size="result">
    <div class="new-game" data-test="new-game-dialog">
      <p class="new-game__text">{{ t('common.newGame.text') }}</p>
      <div class="new-game__actions">
        <AppButton
          :label="t('common.newGame.cancel')"
          severity="secondary"
          rounded
          data-test="new-game-cancel"
          @click="visible = false"
        />
        <AppButton
          :label="t('common.newGame.confirm')"
          icon="pi pi-refresh"
          rounded
          data-test="new-game-confirm"
          @click="confirm"
        />
      </div>
    </div>
  </AppDialog>
</template>

<style scoped>
.new-game {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  text-align: center;
}

.new-game__text {
  margin: 0;
}

.new-game__actions {
  display: flex;
  justify-content: center;
  gap: 0.75rem;
}
</style>
