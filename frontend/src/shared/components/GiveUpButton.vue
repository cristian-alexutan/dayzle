<!--
  GiveUpButton: the flag button at the top of a game and the dialog that asks the player to
  confirm before giving up. It only asks: the game sends the request when it gets `confirm`.
-->
<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import AppButton from './AppButton.vue'
import AppDialog from './AppDialog.vue'
import GameActionButton from './GameActionButton.vue'

defineProps<{ loading?: boolean; disabled?: boolean }>()
const emit = defineEmits<{ confirm: [] }>()
/** Bind it so the game can pause its clock (or its keyboard) while the question is open. */
const visible = defineModel<boolean>('visible', { default: false })

const { t } = useI18n()

function confirm() {
  visible.value = false
  emit('confirm')
}
</script>

<template>
  <GameActionButton
    icon="pi pi-flag"
    :aria-label="t('common.giveUp.label')"
    :title="t('common.giveUp.label')"
    :loading="loading"
    :disabled="disabled"
    data-test="give-up"
    @click="visible = true"
  />
  <AppDialog v-model:visible="visible" :header="t('common.giveUp.title')" size="result">
    <div class="give-up" data-test="give-up-dialog">
      <p class="give-up__text">{{ t('common.giveUp.text') }}</p>
      <div class="give-up__actions">
        <AppButton
          :label="t('common.giveUp.cancel')"
          severity="secondary"
          rounded
          data-test="give-up-cancel"
          @click="visible = false"
        />
        <AppButton
          class="give-up__confirm"
          :label="t('common.giveUp.confirm')"
          icon="pi pi-flag"
          rounded
          data-test="give-up-confirm"
          @click="confirm"
        />
      </div>
    </div>
  </AppDialog>
</template>

<style scoped>
.give-up {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  text-align: center;
}

.give-up__text {
  margin: 0;
}

.give-up__actions {
  display: flex;
  justify-content: center;
  gap: 0.75rem;
}

.give-up__confirm {
  --p-button-primary-background: var(--dz-accent);
  --p-button-primary-border-color: var(--dz-accent);
  --p-button-primary-color: var(--dz-on-accent);
  --p-button-primary-hover-background: var(--dz-accent-strong);
  --p-button-primary-hover-border-color: var(--dz-accent-strong);
  --p-button-primary-hover-color: var(--dz-on-accent-strong);
}
</style>
