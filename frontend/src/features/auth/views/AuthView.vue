<!--
  AuthView: Google sign-in, or going on as a guest, on one card among the games' stickers; a
  signed-in player sees their account and can log out instead.
-->
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'

import AppButton from '@/shared/components/AppButton.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import { GAME_ICONS, gameThemeClass, type GameKey } from '@/shared/games'

import {
  authErrorCode,
  useGoogleLoginMutation,
  useLogoutMutation,
  useSessionQuery,
} from '../api/queries'
import GoogleSignInButton from '../components/GoogleSignInButton.vue'

/** The game stickers around the card: game, size, rotation and place. */
const STICKERS: { game: GameKey; size: string; tilt: string; place: Record<string, string> }[] = [
  { game: 'word', size: '6.875rem', tilt: '-12deg', place: { left: '8%', top: '18%' } },
  { game: 'math', size: '5.5rem', tilt: '8deg', place: { left: '13%', bottom: '14%' } },
  { game: 'geo', size: '4.375rem', tilt: '-6deg', place: { right: '26%', top: '4%' } },
  { game: 'logic', size: '5.75rem', tilt: '10deg', place: { right: '9%', top: '30%' } },
  { game: 'trivia', size: '4.75rem', tilt: '-9deg', place: { right: '15%', bottom: '10%' } },
  { game: 'between', size: '5rem', tilt: '7deg', place: { left: '27%', top: '5%' } },
]

const { t } = useI18n()
const router = useRouter()
const route = useRoute()

const sessionQuery = useSessionQuery()
const loginMutation = useGoogleLoginMutation()
const logoutMutation = useLogoutMutation()

const session = computed(() => sessionQuery.data.value)
const isSignedIn = computed(() => Boolean(session.value?.is_authenticated && session.value?.user))
const errorMessage = ref<string | null>(null)

function handleGoogleCredential(credential: string) {
  errorMessage.value = null
  loginMutation.mutate(credential, {
    onSuccess: () => {
      const next = typeof route.query.next === 'string' ? route.query.next : '/'
      router.push(next.startsWith('/') ? next : '/')
    },
    onError: (error) => {
      const code = authErrorCode(error)
      if (code === 'invalid_google_token') {
        errorMessage.value = t('auth.errors.invalidToken')
      } else if (code === 'google_auth_not_configured') {
        errorMessage.value = t('auth.errors.notConfigured')
      } else {
        errorMessage.value = t('auth.errors.generic')
      }
    },
  })
}

function handleLogout() {
  errorMessage.value = null
  logoutMutation.mutate()
}
</script>

<template>
  <main class="auth-page">
    <span
      v-for="sticker in STICKERS"
      :key="sticker.game"
      class="auth-page__sticker"
      :class="gameThemeClass(sticker.game)"
      :style="{ width: sticker.size, height: sticker.size, rotate: sticker.tilt, ...sticker.place }"
      aria-hidden="true"
    >
      <i :class="GAME_ICONS[sticker.game]" />
    </span>

    <AppSpinner v-if="sessionQuery.isPending.value" :aria-label="t('auth.loading')" />

    <section v-else class="auth-card" data-test="login-card">
      <h1 class="auth-card__title">{{ t('auth.title') }}</h1>

      <div v-if="isSignedIn && session?.user" class="auth-card__body" data-test="signed-in-panel">
        <div class="auth-card__profile">
          <span class="auth-card__avatar" aria-hidden="true">
            <i class="pi pi-user" />
          </span>
          <div class="auth-card__identity">
            <p class="auth-card__name" data-test="user-display-name">
              {{ session.user.display_name }}
            </p>
            <p class="auth-card__email" data-test="user-email">
              {{ session.user.email }}
            </p>
          </div>
        </div>

        <AppMessage severity="success" data-test="signed-in-message">
          {{ t('auth.signedInAs', { name: session.user.display_name }) }}
        </AppMessage>

        <div class="auth-card__buttons">
          <AppButton
            :label="t('auth.backHome')"
            data-test="login-back-home"
            @click="router.push('/')"
          />
          <AppButton
            :label="t('auth.logout')"
            icon="pi pi-sign-out"
            severity="secondary"
            :loading="logoutMutation.isPending.value"
            data-test="logout-button"
            @click="handleLogout"
          />
        </div>
      </div>

      <div v-else class="auth-card__body" data-test="guest-panel">
        <p class="auth-card__subtitle">{{ t('auth.subtitle') }}</p>

        <AppMessage v-if="errorMessage" severity="error" data-test="auth-error">
          {{ errorMessage }}
        </AppMessage>

        <GoogleSignInButton @credential="handleGoogleCredential" />

        <p class="auth-card__or">
          <span aria-hidden="true" />{{ t('auth.or') }}<span aria-hidden="true" />
        </p>

        <AppButton
          class="auth-card__guest"
          :label="t('auth.continueAsGuest')"
          severity="secondary"
          data-test="login-back-home"
          @click="router.push('/')"
        />
        <p class="auth-card__guest-info" data-test="guest-badge">{{ t('auth.guestInfo') }}</p>
      </div>
    </section>
  </main>
</template>

<style scoped>
.auth-page {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - 8rem);
  padding: 1.5rem;
  box-sizing: border-box;
  overflow: hidden;
}

/* A game's sticker, scattered around the card on wide screens. */
.auth-page__sticker {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  border: 5px solid var(--dz-sticker-edge);
  border-radius: 28%;
  background: var(--dz-game);
  box-shadow:
    0 4px 0 var(--dz-game-shadow),
    var(--dz-shadow-lift);
  color: var(--dz-on-game);
  font-size: 2rem;
}

.auth-page__sticker .pi {
  font-size: inherit;
}

.auth-card {
  position: relative;
  width: 100%;
  max-width: 30rem;
  padding: 2.5rem 2.5rem 2.125rem;
  box-sizing: border-box;
  border-radius: 36px;
  background: var(--dz-surface);
  box-shadow:
    0 0 0 2px var(--dz-border),
    0 10px 0 var(--dz-border),
    var(--dz-shadow-lift);
  text-align: center;
}

.auth-card__title {
  margin: 0;
  font-size: 2.75rem;
  line-height: 1.05;
}

.auth-card__body {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
  margin-top: 0.75rem;
}

.auth-card__subtitle {
  margin: 0 0 0.75rem;
  color: var(--dz-text-muted);
  font-size: 1.125rem;
  line-height: 1.45;
}

.auth-card__or {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  align-self: stretch;
  margin: 0.375rem 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
}

.auth-card__or span {
  flex: 1;
  height: 2px;
  background: var(--dz-border);
}

.auth-card__guest {
  align-self: stretch;
  padding-block: 0.9375rem;
  font-size: 1.0625rem;
}

.auth-card__guest.p-button-secondary {
  background: var(--dz-surface-soft);
  box-shadow: none;
}

.auth-card__guest-info {
  margin: 0.25rem 0 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
  line-height: 1.4;
}

.auth-card__profile {
  display: flex;
  align-items: center;
  gap: 0.875rem;
}

.auth-card__avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 3.5rem;
  height: 3.5rem;
  box-sizing: border-box;
  border: 3px solid var(--dz-sticker-edge);
  border-radius: 50%;
  background: var(--dz-game-geo);
  box-shadow: var(--dz-shadow-outline);
  color: var(--dz-on-game);
  font-size: 1.375rem;
}

.auth-card__identity {
  text-align: left;
}

.auth-card__name {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 700;
}

.auth-card__email {
  margin: 0.125rem 0 0;
  color: var(--dz-text-muted);
  font-size: 0.9375rem;
}

.auth-card__buttons {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.75rem;
  margin-top: 0.5rem;
}

/* On narrow screens the stickers would sit under the card: leave them out. */
@media (max-width: 56rem) {
  .auth-page__sticker {
    display: none;
  }

  .auth-card {
    padding: 2rem 1.5rem 1.75rem;
  }

  .auth-card__title {
    font-size: 2.25rem;
  }
}
</style>
