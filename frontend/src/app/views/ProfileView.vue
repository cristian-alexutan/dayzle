<!--
  ProfileView: the player's page. A menu on the left (on a narrow screen folded behind a button
  that names the open section) with the player's name over it picks one section at a time from the other features: stats,
  streaks, badges, friends and the subscription (with its activate/cancel button). A guest sees
  the "sign in" message. The open section is in the URL (`?section=subscription`), so a link can
  open one, a refresh keeps it and Back returns to the one before.
-->
<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'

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
const route = useRoute()
const router = useRouter()
const sessionQuery = useSessionQuery()

const user = computed(() => sessionQuery.data.value?.user ?? null)
const userInitials = computed(() =>
  initials(user.value?.display_name || user.value?.username || '', locale.value),
)

const SECTIONS = [
  { key: 'stats', icon: 'pi pi-chart-bar' },
  { key: 'streaks', icon: 'pi pi-bolt' },
  { key: 'badges', icon: 'pi pi-star' },
  { key: 'friends', icon: 'pi pi-users' },
  { key: 'subscription', icon: 'pi pi-credit-card' },
] as const
type SectionKey = (typeof SECTIONS)[number]['key']

function isSection(value: unknown): value is SectionKey {
  return SECTIONS.some((item) => item.key === value)
}

/** The section in the URL; Statistici when it names none. */
const section = computed<SectionKey>(() => {
  const asked = route.query.section
  return isSection(asked) ? asked : 'stats'
})

/** Opens a section. Picking one is a step Back can undo; arrow keys only replace it. */
function show(key: SectionKey, { replace = false } = {}) {
  if (key === section.value) return
  const to = { query: { ...route.query, section: key === 'stats' ? undefined : key } }
  return replace ? router.replace(to) : router.push(to)
}
const current = computed(() => SECTIONS.find((item) => item.key === section.value)!)
const tabs = ref<HTMLButtonElement[]>([])
// Narrow screens only: whether the folded menu is open. Wide screens always show it.
const menuOpen = ref(false)
const toggle = ref<HTMLButtonElement | null>(null)

function pick(key: SectionKey) {
  menuOpen.value = false
  return show(key)
}

/** Escape folds the menu back and returns to its button. */
function closeMenu() {
  if (!menuOpen.value) return
  menuOpen.value = false
  toggle.value?.focus()
}

/** Arrow keys move between the menu's tabs, Home and End to the first and last. */
async function onTabKey(event: KeyboardEvent, index: number) {
  const last = SECTIONS.length - 1
  const moves: Record<string, number> = {
    ArrowDown: index === last ? 0 : index + 1,
    ArrowRight: index === last ? 0 : index + 1,
    ArrowUp: index === 0 ? last : index - 1,
    ArrowLeft: index === 0 ? last : index - 1,
    Home: 0,
    End: last,
  }
  if (event.key === 'Escape') return closeMenu()
  const next = moves[event.key]
  if (next === undefined) return
  event.preventDefault()
  await show(SECTIONS[next]!.key, { replace: true })
  await nextTick()
  tabs.value[next]?.focus()
}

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
      <aside class="profile__side">
        <section class="profile__hero">
          <span class="profile__avatar" :class="gameThemeClass('geo')" aria-hidden="true">
            {{ userInitials }}
          </span>
          <div class="profile__who">
            <p class="profile__name" data-test="profile-name">{{ user.display_name }}</p>
            <p class="profile__handle">@{{ user.username }}</p>
          </div>
        </section>
        <button
          ref="toggle"
          type="button"
          class="profile__toggle"
          aria-controls="profile-menu"
          :aria-expanded="menuOpen ? 'true' : 'false'"
          :aria-label="t('profile.menuToggle', { section: t(`profile.sections.${current.key}`) })"
          data-test="profile-menu-toggle"
          @click="menuOpen = !menuOpen"
        >
          <i :class="current.icon" aria-hidden="true" />
          <span>{{ t(`profile.sections.${current.key}`) }}</span>
          <i
            class="pi pi-chevron-down profile__chevron"
            :class="{ 'profile__chevron--open': menuOpen }"
            aria-hidden="true"
          />
        </button>
        <div
          id="profile-menu"
          class="profile__menu"
          :class="{ 'profile__menu--open': menuOpen }"
          role="tablist"
          aria-orientation="vertical"
          :aria-label="t('profile.menu')"
        >
          <button
            v-for="(item, index) in SECTIONS"
            :id="`profile-tab-${item.key}`"
            :key="item.key"
            ref="tabs"
            type="button"
            role="tab"
            class="profile__tab"
            :class="{ 'profile__tab--active': section === item.key }"
            :aria-selected="section === item.key ? 'true' : 'false'"
            :aria-controls="section === item.key ? `profile-panel-${item.key}` : undefined"
            :tabindex="section === item.key ? 0 : -1"
            :data-test="`profile-tab-${item.key}`"
            @click="pick(item.key)"
            @keydown="onTabKey($event, index)"
          >
            <i :class="item.icon" aria-hidden="true" />
            <span>{{ t(`profile.sections.${item.key}`) }}</span>
          </button>
        </div>
      </aside>
      <div
        :id="`profile-panel-${section}`"
        class="profile__panel"
        role="tabpanel"
        :aria-labelledby="`profile-tab-${section}`"
        :data-test="`profile-panel-${section}`"
      >
        <ProfileGameStats v-if="section === 'stats'" />
        <ProfileStreaks v-else-if="section === 'streaks'" />
        <BadgeGrid v-else-if="section === 'badges'" />
        <FriendsList v-else-if="section === 'friends'" show-manage-link />
        <SubscriptionPanel v-else @changed="refreshSession" />
      </div>
    </div>
  </GameShell>
</template>

<style scoped>
/* The menu on the left, one section beside it. */
.profile {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.5rem;
  align-items: start;
  width: 100%;
}

@media (min-width: 52rem) {
  .profile {
    grid-template-columns: 16rem minmax(0, 1fr);
    gap: 2rem;
  }

  .profile__side {
    position: sticky;
    top: 1rem;
  }
}

.profile__side {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.25rem;
  border-radius: var(--dz-radius-card);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-card);
}

.profile__hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  text-align: center;
}

/* The player's initials on a round, tilted sticker. */
.profile__avatar {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 5.5rem;
  height: 5.5rem;
  box-sizing: border-box;
  border: 6px solid var(--dz-sticker-edge);
  border-radius: 50%;
  background: var(--dz-game);
  box-shadow:
    0 0 0 2px var(--dz-border),
    0 7px 0 var(--dz-border);
  color: var(--dz-on-game);
  font-size: 2rem;
  font-weight: 700;
  rotate: -4deg;
}

.profile__who {
  min-width: 0;
  max-width: 100%;
}

.profile__name {
  margin: 0;
  overflow-wrap: anywhere;
  color: var(--dz-text);
  font-size: 1.5rem;
  font-weight: 700;
  line-height: 1.15;
}

.profile__handle {
  margin: 0.25rem 0 0;
  overflow-wrap: anywhere;
  color: var(--dz-text-muted);
}

.profile__menu {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.profile__tab {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border: 0;
  border-radius: var(--dz-radius-control);
  background: transparent;
  color: var(--dz-text-muted);
  font: inherit;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
}

.profile__tab:hover {
  background: var(--dz-surface-soft);
  color: var(--dz-text);
}

.profile__tab:focus-visible {
  outline: 3px solid var(--dz-ink);
  outline-offset: 2px;
}

.profile__tab--active,
.profile__tab--active:hover {
  background: var(--dz-ink);
  color: var(--dz-on-ink);
}

.profile__panel {
  min-width: 0;
}

/* The button that unfolds the menu on a narrow screen; a wide screen shows the menu itself. */
.profile__toggle {
  display: none;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.75rem 1rem;
  border: 0;
  border-radius: var(--dz-radius-control);
  background: var(--dz-ink);
  color: var(--dz-on-ink);
  font: inherit;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
}

.profile__toggle:focus-visible {
  outline: 3px solid var(--dz-ink);
  outline-offset: 2px;
}

.profile__chevron {
  margin-left: auto;
  transition: rotate 0.15s ease;
}

.profile__chevron--open {
  rotate: 180deg;
}

@media (prefers-reduced-motion: reduce) {
  .profile__chevron {
    transition: none;
  }
}

/* Narrow: the name in a row, and the menu folded behind the button that names the section. */
@media (max-width: 51.99rem) {
  .profile__hero {
    flex-direction: row;
    text-align: left;
  }

  .profile__avatar {
    width: 4rem;
    height: 4rem;
    border-width: 4px;
    font-size: 1.375rem;
  }

  .profile__toggle {
    display: flex;
  }

  .profile__menu {
    display: none;
  }

  .profile__menu--open {
    display: flex;
  }
}
</style>
