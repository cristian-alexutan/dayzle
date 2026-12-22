<!-- FriendSearch: Search users by display name and send or respond to friend requests. -->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppCard from '@/shared/components/AppCard.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'

import {
  socialErrorKey,
  useAcceptFriendRequestMutation,
  useDeclineFriendRequestMutation,
  useSendFriendRequestMutation,
  useUserSearchQuery,
} from '../api/queries'

const SEARCH_DEBOUNCE_MS = 200

const { t } = useI18n()
const rawInput = ref('')
const activeQuery = ref('')
let debounceTimer: ReturnType<typeof setTimeout> | undefined

watch(rawInput, (value) => {
  clearTimeout(debounceTimer)
  const trimmed = value.trim()
  if (!trimmed) {
    activeQuery.value = ''
    return
  }
  debounceTimer = setTimeout(() => {
    activeQuery.value = trimmed
  }, SEARCH_DEBOUNCE_MS)
})

onBeforeUnmount(() => {
  clearTimeout(debounceTimer)
})

function submitSearch() {
  clearTimeout(debounceTimer)
  activeQuery.value = rawInput.value.trim()
}

function clearSearch() {
  clearTimeout(debounceTimer)
  rawInput.value = ''
  activeQuery.value = ''
}

const searchQuery = useUserSearchQuery(activeQuery)
const sendMutation = useSendFriendRequestMutation()
const acceptMutation = useAcceptFriendRequestMutation()
const declineMutation = useDeclineFriendRequestMutation()

const hasQuery = computed(() => activeQuery.value.length > 0)
const results = computed(() => searchQuery.data.value?.results ?? [])
const isLoading = computed(() => hasQuery.value && searchQuery.isPending.value)

const actionError = computed(() => {
  const err =
    sendMutation.error.value ??
    acceptMutation.error.value ??
    declineMutation.error.value ??
    searchQuery.error.value
  return err ? t(socialErrorKey(err)) : null
})

function handleSend(userId: number) {
  sendMutation.reset()
  sendMutation.mutate(userId)
}

function handleAccept(friendshipId: number) {
  acceptMutation.reset()
  acceptMutation.mutate(friendshipId)
}

function handleDecline(friendshipId: number) {
  declineMutation.reset()
  declineMutation.mutate(friendshipId)
}
</script>

<template>
  <AppCard class="social-card" data-test="friend-search-card">
    <template #title>
      <div class="social-card__title">
        <i class="pi pi-search social-card__icon" aria-hidden="true" />
        <span>{{ t('social.search.title') }}</span>
      </div>
    </template>

    <template #content>
      <div class="friend-search">
        <form class="friend-search__form" @submit.prevent="submitSearch">
          <div class="friend-search__input-wrap">
            <i class="pi pi-search friend-search__input-icon" aria-hidden="true" />
            <input
              v-model="rawInput"
              type="search"
              class="friend-search__input"
              :placeholder="t('social.search.placeholder')"
              :aria-label="t('social.search.placeholder')"
              data-test="friends-search-input"
            />
          </div>
          <AppButton
            v-if="rawInput"
            type="button"
            icon="pi pi-times"
            :aria-label="t('social.search.clear')"
            text
            severity="secondary"
            data-test="friends-search-clear"
            @click="clearSearch"
          />
          <AppButton
            type="submit"
            :label="t('social.search.button')"
            icon="pi pi-search"
            data-test="friends-search-submit"
          />
        </form>

        <AppMessage v-if="actionError" severity="error" data-test="friend-search-error">
          {{ actionError }}
        </AppMessage>

        <div v-if="isLoading" class="social-card__center">
          <AppSpinner :aria-label="t('social.loading')" />
        </div>

        <p
          v-else-if="hasQuery && results.length === 0 && !searchQuery.isError.value"
          class="social-card__empty"
          data-test="search-empty"
        >
          {{ t('social.search.empty') }}
        </p>

        <ul
          v-else-if="hasQuery && results.length > 0"
          class="social-list"
          data-test="search-results"
        >
          <li
            v-for="item in results"
            :key="item.id"
            class="social-list__row"
            :data-test="`search-result-${item.id}`"
          >
            <div class="social-list__user">
              <span class="social-list__name">{{ item.display_name }}</span>
              <span class="social-list__handle">@{{ item.username }}</span>
            </div>

            <div class="social-list__actions">
              <AppButton
                v-if="item.relationship === 'none'"
                :label="t('social.search.addFriend')"
                icon="pi pi-user-plus"
                size="small"
                :loading="sendMutation.isPending.value && sendMutation.variables.value === item.id"
                :data-test="`add-friend-${item.id}`"
                @click="handleSend(item.id)"
              />

              <span
                v-else-if="item.relationship === 'request_sent'"
                class="social-badge social-badge--muted"
                :data-test="`status-request-sent-${item.id}`"
              >
                {{ t('social.search.requestSent') }}
              </span>

              <template v-else-if="item.relationship === 'request_received' && item.friendship_id">
                <AppButton
                  :label="t('social.requests.accept')"
                  icon="pi pi-check"
                  size="small"
                  :loading="
                    acceptMutation.isPending.value &&
                    acceptMutation.variables.value === item.friendship_id
                  "
                  :data-test="`search-accept-${item.id}`"
                  @click="handleAccept(item.friendship_id)"
                />
                <AppButton
                  :label="t('social.requests.decline')"
                  icon="pi pi-times"
                  size="small"
                  severity="secondary"
                  text
                  :loading="
                    declineMutation.isPending.value &&
                    declineMutation.variables.value === item.friendship_id
                  "
                  :data-test="`search-decline-${item.id}`"
                  @click="handleDecline(item.friendship_id)"
                />
              </template>

              <span
                v-else-if="item.relationship === 'friend'"
                class="social-badge social-badge--friend"
                :data-test="`status-friend-${item.id}`"
              >
                <i class="pi pi-check" aria-hidden="true" />
                {{ t('social.search.alreadyFriend') }}
              </span>
            </div>
          </li>
        </ul>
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

.friend-search {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.friend-search__form {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.friend-search__input-wrap {
  position: relative;
  flex: 1 1 14rem;
  display: flex;
  align-items: center;
}

.friend-search__input-icon {
  position: absolute;
  left: 1rem;
  color: var(--dz-text-muted);
  pointer-events: none;
}

.friend-search__input {
  width: 100%;
  box-sizing: border-box;
  padding: 0.75rem 1rem 0.75rem 2.5rem;
  border: 2px solid var(--dz-border);
  border-radius: 16px;
  background: var(--dz-surface);
  color: var(--dz-text);
  font-size: 1rem;
  font-family: inherit;
}

.friend-search__input:focus {
  border-color: var(--dz-ink);
  outline: none;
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
  gap: 0.3rem;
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

.social-badge--friend {
  background: var(--dz-primary);
  color: var(--dz-on-primary);
}
</style>
