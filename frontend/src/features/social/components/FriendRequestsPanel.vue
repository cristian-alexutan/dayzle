<!-- FriendRequestsPanel: Lists received friend requests (Accept/Decline) and pending sent requests. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppCard from '@/shared/components/AppCard.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'

import {
  socialErrorKey,
  useAcceptFriendRequestMutation,
  useDeclineFriendRequestMutation,
  useFriendRequestsQuery,
} from '../api/queries'

const { t } = useI18n()

const requestsQuery = useFriendRequestsQuery()
const acceptMutation = useAcceptFriendRequestMutation()
const declineMutation = useDeclineFriendRequestMutation()

const received = computed(() => requestsQuery.data.value?.received ?? [])
const sent = computed(() => requestsQuery.data.value?.sent ?? [])

const actionError = computed(() => {
  const err = acceptMutation.error.value ?? declineMutation.error.value
  return err ? t(socialErrorKey(err)) : null
})

function handleAccept(requestId: number) {
  acceptMutation.reset()
  declineMutation.reset()
  acceptMutation.mutate(requestId)
}

function handleDecline(requestId: number) {
  acceptMutation.reset()
  declineMutation.reset()
  declineMutation.mutate(requestId)
}
</script>

<template>
  <AppCard class="social-card" data-test="friend-requests-card">
    <template #title>
      <div class="social-card__title">
        <i class="pi pi-inbox social-card__icon" aria-hidden="true" />
        <span>{{ t('social.requests.title') }}</span>
      </div>
    </template>

    <template #content>
      <div v-if="requestsQuery.isPending.value" class="social-card__center">
        <AppSpinner :aria-label="t('social.loading')" />
      </div>

      <ErrorState
        v-else-if="requestsQuery.isError.value"
        :message="t(socialErrorKey(requestsQuery.error.value))"
        retryable
        @retry="requestsQuery.refetch()"
      />

      <div v-else class="requests-panel">
        <AppMessage v-if="actionError" severity="error" data-test="requests-action-error">
          {{ actionError }}
        </AppMessage>

        <section class="requests-panel__section" data-test="received-requests-section">
          <h3 class="requests-panel__heading">{{ t('social.requests.receivedTitle') }}</h3>
          <p
            v-if="received.length === 0"
            class="social-card__empty"
            data-test="received-requests-empty"
          >
            {{ t('social.requests.receivedEmpty') }}
          </p>
          <ul v-else class="social-list" data-test="received-requests">
            <li
              v-for="req in received"
              :key="req.id"
              class="social-list__row"
              :data-test="`received-request-${req.id}`"
            >
              <div class="social-list__user">
                <span class="social-list__name">{{ req.from_user.display_name }}</span>
                <span class="social-list__handle">@{{ req.from_user.username }}</span>
              </div>
              <div class="social-list__actions">
                <AppButton
                  :label="t('social.requests.accept')"
                  icon="pi pi-check"
                  size="small"
                  :loading="
                    acceptMutation.isPending.value && acceptMutation.variables.value === req.id
                  "
                  :data-test="`accept-request-${req.id}`"
                  @click="handleAccept(req.id)"
                />
                <AppButton
                  :label="t('social.requests.decline')"
                  icon="pi pi-times"
                  size="small"
                  severity="secondary"
                  text
                  :loading="
                    declineMutation.isPending.value && declineMutation.variables.value === req.id
                  "
                  :data-test="`decline-request-${req.id}`"
                  @click="handleDecline(req.id)"
                />
              </div>
            </li>
          </ul>
        </section>

        <section class="requests-panel__section" data-test="sent-requests-section">
          <h3 class="requests-panel__heading">{{ t('social.requests.sentTitle') }}</h3>
          <p v-if="sent.length === 0" class="social-card__empty" data-test="sent-requests-empty">
            {{ t('social.requests.sentEmpty') }}
          </p>
          <ul v-else class="social-list" data-test="sent-requests">
            <li
              v-for="req in sent"
              :key="req.id"
              class="social-list__row"
              :data-test="`sent-request-${req.id}`"
            >
              <div class="social-list__user">
                <span class="social-list__name">{{ req.to_user.display_name }}</span>
                <span class="social-list__handle">@{{ req.to_user.username }}</span>
              </div>
              <span class="social-badge social-badge--muted" :data-test="`sent-pending-${req.id}`">
                {{ t('social.requests.pending') }}
              </span>
            </li>
          </ul>
        </section>
      </div>
    </template>
  </AppCard>
</template>

<style scoped>
.social-card {
  width: 100%;
}

.social-card__title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--dz-text);
  font-size: 1.25rem;
  font-weight: 700;
}

/* The card's icon on a small soft tile, like the rules' icons. */
.social-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: 12px;
  background: var(--dz-surface-soft);
  color: var(--dz-link);
  font-size: 1rem;
}

.social-card__center {
  display: flex;
  justify-content: center;
  padding: 1rem 0;
}

.social-card__empty {
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 0.95rem;
}

.requests-panel {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.requests-panel__section {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.requests-panel__heading {
  margin: 0;
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--dz-text);
}

.social-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.social-list__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  padding: 0.75rem 0.875rem;
  border-radius: 16px;
  background: var(--dz-surface-soft);
}

.social-list__user {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  min-width: 0;
}

.social-list__name {
  color: var(--dz-text);
  font-weight: 700;
}

.social-list__handle {
  color: var(--dz-text-muted);
  font-size: 0.85rem;
}

.social-list__actions {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.social-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.3rem 0.65rem;
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 600;
}

.social-badge--muted {
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-outline);
  color: var(--dz-text-muted);
}
</style>
