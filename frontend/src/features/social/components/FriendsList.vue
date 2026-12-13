<!-- FriendsList: Reusable list of accepted friends, shown on the friends and profile pages. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppCard from '@/shared/components/AppCard.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'

import { socialErrorKey, useFriendsQuery } from '../api/queries'

defineProps<{ showManageLink?: boolean }>()

const { t } = useI18n()
const friendsQuery = useFriendsQuery()

const friends = computed(() => friendsQuery.data.value?.friends ?? [])
</script>

<template>
  <AppCard class="social-card" data-test="friends-list-card">
    <template #title>
      <div class="friends-card__header">
        <div class="social-card__title">
          <i class="pi pi-users social-card__icon" aria-hidden="true" />
          <span>{{ t('social.friends.title') }}</span>
          <span v-if="!friendsQuery.isPending.value" class="friends-card__count">
            {{ friends.length }}
          </span>
        </div>
        <RouterLink
          v-if="showManageLink"
          to="/friends"
          class="friends-card__manage"
          data-test="manage-friends-link"
        >
          {{ t('social.friends.manage') }}
        </RouterLink>
      </div>
    </template>

    <template #content>
      <div v-if="friendsQuery.isPending.value" class="social-card__center">
        <AppSpinner :aria-label="t('social.loading')" />
      </div>

      <ErrorState
        v-else-if="friendsQuery.isError.value"
        :message="t(socialErrorKey(friendsQuery.error.value))"
        retryable
        @retry="friendsQuery.refetch()"
      />

      <p v-else-if="friends.length === 0" class="social-card__empty" data-test="friends-empty">
        {{ t('social.friends.empty') }}
      </p>

      <ul v-else class="social-list" data-test="friends-list">
        <li
          v-for="friend in friends"
          :key="friend.id"
          class="social-list__row"
          :data-test="`friend-item-${friend.id}`"
        >
          <div class="friends-card__person">
            <span class="friends-card__avatar" aria-hidden="true">
              <i class="pi pi-user" />
            </span>
            <div class="social-list__user">
              <span class="social-list__name">{{ friend.display_name }}</span>
              <span class="social-list__handle">@{{ friend.username }}</span>
            </div>
          </div>
        </li>
      </ul>
    </template>
  </AppCard>
</template>

<style scoped>
.social-card {
  width: 100%;
  border: 1px solid var(--dz-border);
  background: var(--dz-surface);
}

.friends-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.social-card__title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--dz-text);
  font-size: 1.15rem;
  font-weight: 700;
}

.social-card__icon {
  color: var(--dz-primary-strong);
}

.friends-card__count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.5rem;
  padding: 0.1rem 0.45rem;
  border-radius: 999px;
  background: var(--dz-page);
  color: var(--dz-text-muted);
  font-size: 0.85rem;
  font-weight: 700;
}

.friends-card__manage {
  color: var(--dz-primary-strong);
  font-size: 0.9rem;
  font-weight: 600;
  text-decoration: none;
}

.friends-card__manage:hover {
  text-decoration: underline;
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
  padding: 0.65rem 0.85rem;
  border: 1px solid var(--dz-border);
  border-radius: 0.65rem;
  background: var(--dz-page);
}

.friends-card__person {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.friends-card__avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.15rem;
  height: 2.15rem;
  border-radius: 999px;
  background: var(--dz-primary);
  color: var(--dz-on-primary);
  font-size: 0.95rem;
  flex-shrink: 0;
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
</style>
