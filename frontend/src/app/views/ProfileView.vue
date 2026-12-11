<!--
  ProfileView: the player's page. It puts the sections of the other features together: name,
  subscription (with its activate/cancel button), streaks, stats, badges and friends. A guest
  sees the "sign in" message.
-->
<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { sessionKey, useSessionQuery } from '@/features/auth'
import { FriendsList } from '@/features/social'
import { BadgeGrid, ProfileGameStats, ProfileStreaks } from '@/features/stats'
import { SubscriptionPanel } from '@/features/subscription'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import GameShell from '@/shared/components/GameShell.vue'
import LockedPage from '@/shared/components/LockedPage.vue'

const { t } = useI18n()
const queryClient = useQueryClient()
const sessionQuery = useSessionQuery()

const user = computed(() => sessionQuery.data.value?.user ?? null)

/** The subscription changed: the session carries it too, and the header shows what it unlocks. */
function refreshSession() {
  return queryClient.invalidateQueries({ queryKey: sessionKey })
}
</script>

<template>
  <GameShell :title="t('profile.title')" wide>
    <AppSpinner v-if="sessionQuery.isPending.value" :aria-label="t('profile.loading')" />
    <LockedPage v-else-if="!user" variant="signIn" data-test="profile-locked" />
    <div v-else class="profile" data-test="profile-page">
      <p class="profile__name" data-test="profile-name">{{ user.display_name }}</p>
      <SubscriptionPanel @changed="refreshSession" />
      <ProfileStreaks />
      <ProfileGameStats />
      <BadgeGrid />
      <FriendsList show-manage-link />
    </div>
  </GameShell>
</template>

<style scoped>
.profile {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  width: 100%;
  max-width: 40rem;
}

.profile__name {
  margin: 0;
  font-size: 1.4rem;
  font-weight: 800;
  text-align: center;
  color: var(--dz-text);
}
</style>
