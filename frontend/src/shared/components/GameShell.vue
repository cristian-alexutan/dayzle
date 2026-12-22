<!--
  GameShell: the common frame of a page: its title, actions and content. With `game`, it is a
  game's frame: the page takes the game's tinted color, a link leads back to the game's landing
  page, and the title sits next to the game's sticker, with `subtitle` (such as the date) under it.
-->
<script setup lang="ts">
import { inject } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, routerKey } from 'vue-router'

import { GAME_ICONS, gameThemeClass, type GameKey } from '../games'

/**
 * `wide` gives pages built around a large picture or table (the GeoGuesser, the profile) more
 * room. The `title` slot replaces how the title is drawn (a logo-like title); `title` stays its
 * text. The `actions` slot puts buttons (such as a hint) at the right of the title.
 */
defineProps<{ title: string; wide?: boolean; game?: GameKey; subtitle?: string }>()

const { t } = useI18n()
/** The back link needs the router; a component test may mount a game without one. */
const hasRouter = inject(routerKey, null) !== null
</script>

<template>
  <main
    class="game-shell"
    :class="[{ 'game-shell--wide': wide, 'game-shell--game': game }, game && gameThemeClass(game)]"
  >
    <div v-if="game" class="game-shell__backdrop" aria-hidden="true" />
    <RouterLink
      v-if="game && hasRouter"
      :to="`/games/${game}`"
      class="game-shell__back"
      data-test="game-back"
    >
      <i class="pi pi-arrow-left" aria-hidden="true" />
      <span>{{ t(`home.games.${game}.title`) }}</span>
    </RouterLink>
    <header class="game-shell__header">
      <span v-if="game" class="game-shell__sticker" aria-hidden="true">
        <i :class="GAME_ICONS[game]" />
      </span>
      <div class="game-shell__heading">
        <h1 class="game-shell__title">
          <slot name="title">{{ title }}</slot>
        </h1>
        <p v-if="subtitle" class="game-shell__subtitle">{{ subtitle }}</p>
      </div>
      <div v-if="$slots.actions" class="game-shell__actions">
        <slot name="actions" />
      </div>
    </header>
    <div class="game-shell__body">
      <slot />
    </div>
  </main>
</template>

<style scoped>
.game-shell {
  position: relative;
  max-width: 36rem;
  margin: 0 auto;
  padding: 0.5rem 1.25rem 2.5rem;
  box-sizing: border-box;
}

.game-shell--wide {
  max-width: 64rem;
}

/* The game's tinted page with its dots, behind the whole window, the header included. */
.game-shell__backdrop {
  position: fixed;
  inset: 0;
  z-index: -1;
  background-color: var(--dz-game-page);
  background-image: radial-gradient(var(--dz-game-dot) 1.5px, transparent 1.5px);
  background-size: 22px 22px;
}

.game-shell__back {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  margin-bottom: 0.75rem;
  color: var(--dz-text-muted);
  font-size: 0.9375rem;
  font-weight: 600;
  text-decoration: none;
}

.game-shell__back:hover {
  color: var(--dz-text);
}

.game-shell__header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1rem;
  margin-bottom: 1.25rem;
}

.game-shell__sticker {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 3rem;
  height: 3rem;
  box-sizing: border-box;
  border: 3px solid var(--dz-sticker-edge);
  border-radius: 14px;
  background: var(--dz-game);
  box-shadow: 0 4px 0 var(--dz-game-shadow);
  color: var(--dz-on-game);
  rotate: -5deg;
}

.game-shell__sticker .pi {
  font-size: 1.375rem;
}

.game-shell__heading {
  flex: 1 1 auto;
  min-width: 0;
}

.game-shell__title {
  margin: 0;
  font-size: 1.75rem;
  line-height: 1.1;
}

.game-shell--game .game-shell__title {
  font-size: 1.625rem;
}

.game-shell__subtitle {
  margin: 0.1875rem 0 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
}

.game-shell__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.game-shell__body {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}
</style>
