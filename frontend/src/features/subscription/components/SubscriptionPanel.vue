<!--
  SubscriptionPanel: the player's subscription on the profile page, with the button to activate
  or cancel it. There is no payment: it only turns the archive on or off.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppCard from '@/shared/components/AppCard.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'

import { useActivateMutation, useCancelMutation, useSubscriptionQuery } from '../api/queries'

const emit = defineEmits<{ changed: [] }>()

const { t } = useI18n()
const query = useSubscriptionQuery()
const activate = useActivateMutation()
const cancel = useCancelMutation()

const status = computed(() => query.data.value)
const busy = computed(() => activate.isPending.value || cancel.isPending.value)
const failed = computed(() => activate.isError.value || cancel.isError.value)

function toggle() {
  const mutation = status.value?.is_subscriber ? cancel : activate
  mutation.mutate(undefined, { onSuccess: () => emit('changed') })
}
</script>

<template>
  <AppCard class="subscription" data-test="subscription-panel">
    <template #title>{{ t('subscription.title') }}</template>
    <template #content>
      <AppSpinner v-if="query.isPending.value" :aria-label="t('subscription.loading')" />
      <ErrorState
        v-else-if="query.isError.value"
        :message="t('subscription.errors.generic')"
        retryable
        @retry="query.refetch()"
      />
      <div v-else-if="status" class="subscription__body">
        <p class="subscription__status" data-test="subscription-status">
          <template v-if="status.tier === 'admin'">{{ t('subscription.admin') }}</template>
          <template v-else-if="status.is_subscriber">{{ t('subscription.active') }}</template>
          <template v-else>{{ t('subscription.inactive') }}</template>
        </p>
        <AppMessage v-if="failed" severity="error">{{
          t('subscription.errors.generic')
        }}</AppMessage>
        <AppButton
          v-if="status.tier !== 'admin'"
          :label="status.is_subscriber ? t('subscription.cancel') : t('subscription.activate')"
          :icon="status.is_subscriber ? 'pi pi-times' : 'pi pi-star'"
          :severity="status.is_subscriber ? 'secondary' : undefined"
          rounded
          :loading="busy"
          data-test="subscription-toggle"
          @click="toggle"
        />
      </div>
    </template>
  </AppCard>
</template>

<style scoped>
.subscription {
  width: 100%;
  border: 1px solid var(--dz-border);
  background: var(--dz-surface);
}

.subscription__body {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.85rem;
}

.subscription__status {
  margin: 0;
  color: var(--dz-text-muted);
}
</style>
