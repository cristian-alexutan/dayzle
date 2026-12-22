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
import { gameThemeClass } from '@/shared/games'
import { initials } from '@/shared/utils/initials'

const { t, locale } = useI18n()
const queryClient = useQueryClient()
const sessionQuery = useSessionQuery()

const user = computed(() => sessionQuery.data.value?.user ?? null)
const userInitials = computed(() =>
  initials(user.value?.display_name || user.value?.username || '', locale.value),
)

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
      <section class="profile__hero">
        <span class="profile__avatar" :class="gameThemeClass('geo')" aria-hidden="true">
          {{ userInitials }}
        </span>
        <div>
          <p class="profile__name" data-test="profile-name">{{ user.display_name }}</p>
          <p class="profile__handle">@{{ user.username }}</p>
        </div>
      </section>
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
  gap: 2rem;
  width: 100%;
}

.profile__hero {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1.25rem;
}

/* The player's initials on a round, tilted sticker. */
.profile__avatar {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 6rem;
  height: 6rem;
  box-sizing: border-box;
  border: 6px solid var(--dz-sticker-edge);
  border-radius: 50%;
  background: var(--dz-game);
  box-shadow:
    0 0 0 2px var(--dz-border),
    0 8px 0 var(--dz-border);
  color: var(--dz-on-game);
  font-size: 2.25rem;
  font-weight: 700;
  rotate: -4deg;
}

.profile__name {
  margin: 0;
  color: var(--dz-text);
  font-size: clamp(1.75rem, 6vw, 2.5rem);
  font-weight: 700;
  line-height: 1.1;
}

.profile__handle {
  margin: 0.25rem 0 0;
  color: var(--dz-text-muted);
}
</style>
