<!--
  AppHeader: the top bar. The dayzle logo, the main pages in a pill, and on the right the
  language and theme controls, then the player's daily streak and their avatar (or Sign in).
  On a phone the pill moves under the logo and scrolls sideways.
-->
<script setup lang="ts">
import { computed, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'

import { useStreaksQuery } from '@/api/stats'
import { useLogoutMutation, useSessionQuery } from '@/features/auth'
import AppButton from '@/shared/components/AppButton.vue'
import { useThemeStore } from '@/shared/stores/theme'

import { storeLocale, type AppLocale } from '../i18n'

const THEME_ICONS = { light: 'pi pi-sun', dark: 'pi pi-moon', auto: 'pi pi-desktop' }
/** The logo's letters, each in its own color (`--dz-logo-1` to `--dz-logo-5`, then ink). */
const LOGO = ['d', 'a', 'y', 'z', 'l', 'e']

const { t, locale } = useI18n({ useScope: 'global' })
const theme = useThemeStore()

const sessionQuery = useSessionQuery()
const logoutMutation = useLogoutMutation()
const session = computed(() => sessionQuery.data.value)
const user = computed(() => (session.value?.is_authenticated ? session.value.user : null))
const streaksQuery = useStreaksQuery(() => Boolean(user.value))
const hasArchive = computed(() => {
  const tier = user.value?.tier
  return tier === 'subscriber' || tier === 'admin'
})
const themeLabel = computed(() => t(`header.theme.${theme.mode}`))
const streak = computed(() => streaksQuery.data.value?.platform.current)

/** Up to two letters of the player's name for their avatar: "Andrei Maxim" is AM. */
const initials = computed(() => {
  const name = user.value?.display_name?.trim() || user.value?.username || ''
  const words = name.split(/\s+/).filter(Boolean)
  const letters = words.length > 1 ? words[0]![0]! + words[1]![0]! : name.slice(0, 2)
  return letters.toLocaleUpperCase(locale.value)
})

watchEffect(() => {
  document.documentElement.lang = locale.value
})

function toggleLocale() {
  const next: AppLocale = locale.value === 'ro' ? 'en' : 'ro'
  locale.value = next
  storeLocale(next)
}

function handleLogout() {
  logoutMutation.mutate()
}
</script>

<template>
  <header class="app-header">
    <div class="app-header__bar">
      <RouterLink to="/" class="app-header__brand" aria-label="Dayzle" data-test="brand-link">
        <span
          v-for="(letter, index) in LOGO"
          :key="index"
          class="app-header__letter"
          :class="`app-header__letter--${index + 1}`"
          aria-hidden="true"
          >{{ letter }}</span
        >
      </RouterLink>

      <nav class="app-header__nav" :aria-label="t('header.nav')">
        <RouterLink to="/" class="app-header__link" data-test="home-link">
          {{ t('header.home') }}
        </RouterLink>
        <RouterLink to="/archive" class="app-header__link" data-test="archive-link">
          <i v-if="!hasArchive" class="pi pi-lock" aria-hidden="true" />
          {{ t('header.archive') }}
        </RouterLink>
        <RouterLink to="/leaderboards" class="app-header__link" data-test="leaderboards-link">
          {{ t('header.leaderboards') }}
        </RouterLink>
        <RouterLink to="/friends" class="app-header__link" data-test="friends-link">
          {{ t('header.friends') }}
        </RouterLink>
      </nav>

      <div class="app-header__actions">
        <AppButton
          class="app-header__control"
          :label="locale.toUpperCase()"
          :aria-label="t('header.language')"
          :title="t('header.language')"
          text
          severity="secondary"
          data-test="language"
          @click="toggleLocale"
        />
        <AppButton
          class="app-header__control"
          :icon="THEME_ICONS[theme.mode]"
          :aria-label="themeLabel"
          :title="themeLabel"
          text
          severity="secondary"
          data-test="theme"
          @click="theme.cycle()"
        />

        <template v-if="user">
          <span
            v-if="streak !== undefined"
            class="dz-chip app-header__streak"
            :class="{ 'app-header__streak--none': streak === 0 }"
            :title="t('common.streak.platform')"
            data-test="header-streak"
          >
            <i class="pi pi-bolt" aria-hidden="true" />
            {{ t('common.streak.days', { count: streak }, streak) }}
          </span>
          <RouterLink
            to="/profile"
            class="app-header__avatar"
            :aria-label="user.display_name"
            :title="user.display_name"
            data-test="user-chip"
          >
            <span aria-hidden="true">{{ initials }}</span>
          </RouterLink>
          <AppButton
            class="app-header__control"
            icon="pi pi-sign-out"
            :aria-label="t('header.logout')"
            :title="t('header.logout')"
            text
            severity="secondary"
            :loading="logoutMutation.isPending.value"
            data-test="logout-link"
            @click="handleLogout"
          />
        </template>
        <RouterLink v-else to="/login" class="app-header__login" data-test="login-link">
          {{ t('header.login') }}
        </RouterLink>
      </div>
    </div>
  </header>
</template>

<style scoped>
.app-header__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem 1.75rem;
  max-width: 80rem;
  margin: 0 auto;
  padding: 1.25rem 2rem;
  box-sizing: border-box;
}

.app-header__brand {
  display: flex;
  font-size: 2.125rem;
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1;
  text-decoration: none;
}

.app-header__letter--1 {
  color: var(--dz-logo-1);
}

.app-header__letter--2 {
  color: var(--dz-logo-2);
}

.app-header__letter--3 {
  color: var(--dz-logo-3);
}

.app-header__letter--4 {
  color: var(--dz-logo-4);
}

.app-header__letter--5 {
  color: var(--dz-logo-5);
}

.app-header__letter--6 {
  color: var(--dz-text);
}

.app-header__nav {
  display: flex;
  gap: 0.25rem;
  padding: 5px;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-chip);
}

.app-header__link {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.5625rem 1.125rem;
  border-radius: var(--dz-radius-pill);
  color: var(--dz-text-muted);
  font-size: 0.9375rem;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  transition:
    background 0.15s,
    color 0.15s;
}

.app-header__link .pi {
  font-size: 0.8rem;
}

.app-header__link:hover {
  color: var(--dz-text);
  background: var(--dz-surface-soft);
}

.app-header__link.router-link-exact-active {
  background: var(--dz-ink);
  color: var(--dz-on-ink);
}

.app-header__actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-left: auto;
}

.app-header__control {
  min-width: 2.75rem;
  height: 2.75rem;
}

.app-header__streak .pi {
  color: var(--dz-streak);
}

.app-header__streak--none {
  color: var(--dz-text-muted);
}

.app-header__avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 2.875rem;
  height: 2.875rem;
  box-sizing: border-box;
  border: 3px solid var(--dz-sticker-edge);
  border-radius: 50%;
  background: var(--dz-game-geo);
  box-shadow: var(--dz-shadow-outline);
  color: var(--dz-on-game);
  font-weight: 700;
  text-decoration: none;
}

.app-header__login {
  display: inline-flex;
  align-items: center;
  padding: 0.625rem 1.25rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-ink);
  box-shadow: 0 4px 0 var(--dz-ink-shadow);
  color: var(--dz-on-ink);
  font-weight: 600;
  text-decoration: none;
}

@media (max-width: 56rem) {
  .app-header__bar {
    padding: 1rem 1.25rem 0.5rem;
    gap: 0.75rem;
  }

  .app-header__brand {
    font-size: 1.875rem;
  }

  /* The pages go under the logo, in a row that scrolls sideways if it doesn't fit. */
  .app-header__nav {
    order: 3;
    flex: 1 0 100%;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .app-header__actions {
    gap: 0.25rem;
  }

  .app-header__link {
    flex: 1 0 auto;
    justify-content: center;
    padding: 0.5rem 0.75rem;
    font-size: 0.875rem;
  }

  .app-header__login {
    padding: 0.5rem 0.875rem;
    font-size: 0.875rem;
  }
}
</style>
