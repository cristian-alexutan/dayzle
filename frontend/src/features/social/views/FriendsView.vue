<!-- FriendsView: Search users, manage incoming/sent friend requests, and view accepted friends. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppSpinner from '@/shared/components/AppSpinner.vue'
import GameShell from '@/shared/components/GameShell.vue'
import LockedPage from '@/shared/components/LockedPage.vue'

import { isAuthRequiredError, useFriendRequestsQuery, useFriendsQuery } from '../api/queries'
import FriendRequestsPanel from '../components/FriendRequestsPanel.vue'
import FriendsList from '../components/FriendsList.vue'
import FriendSearch from '../components/FriendSearch.vue'

const { t } = useI18n()

const friendsQuery = useFriendsQuery()
const requestsQuery = useFriendRequestsQuery()

const isInitialLoading = computed(
  () => friendsQuery.isPending.value && requestsQuery.isPending.value,
)
const requiresSignIn = computed(
  () =>
    isAuthRequiredError(friendsQuery.error.value) || isAuthRequiredError(requestsQuery.error.value),
)
</script>

<template>
  <GameShell :title="t('social.title')" wide>
    <AppSpinner v-if="isInitialLoading" :aria-label="t('social.loading')" />

    <LockedPage
      v-else-if="requiresSignIn"
      variant="signIn"
      :message="t('social.signInRequired')"
      data-test="friends-locked"
    />

    <div v-else class="friends-layout" data-test="friends-page">
      <FriendSearch />
      <div class="friends-layout__columns">
        <FriendRequestsPanel />
        <FriendsList />
      </div>
    </div>
  </GameShell>
</template>

<style scoped>
.friends-layout {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  width: 100%;
}

.friends-layout__columns {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr));
  gap: 1.25rem;
  align-items: start;
}
</style>
