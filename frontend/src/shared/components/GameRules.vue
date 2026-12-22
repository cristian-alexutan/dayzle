<!--
  GameRules: a game's rules, grouped under headings. The same rules are on the game's landing
  page and in its "?" dialog (HowToPlay).
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { GAME_RULES, type GameKey } from '../games'

const props = defineProps<{ game: GameKey }>()

const { t } = useI18n()

const sections = computed(() =>
  GAME_RULES[props.game].map((section) => ({
    heading: t(`common.howToPlay.${section.heading}Heading`),
    rules: section.rules.map((rule) => ({
      icon: rule.icon,
      text: t(`rules.${props.game}.${rule.key}`, rule.params ?? {}),
    })),
  })),
)
</script>

<template>
  <div class="game-rules" :data-test="`rules-${game}`">
    <template v-for="section in sections" :key="section.heading">
      <p class="game-rules__heading">{{ section.heading }}</p>
      <ul class="game-rules__list">
        <li v-for="(rule, index) in section.rules" :key="index">
          <i :class="rule.icon" aria-hidden="true" />
          <span>{{ rule.text }}</span>
        </li>
      </ul>
    </template>
  </div>
</template>

<style scoped>
/* The icons sit on small tiles in the game's color (inside a `gameThemeClass` element). */
.game-rules {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.game-rules__heading {
  margin: 0.75rem 0 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.game-rules__heading:first-child {
  margin-top: 0;
}

.game-rules__list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.game-rules__list li {
  display: flex;
  align-items: flex-start;
  gap: 0.875rem;
  line-height: 1.45;
}

.game-rules__list i {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 12px;
  background: var(--dz-game-page, var(--dz-surface-soft));
  color: var(--dz-game-strong, var(--dz-link));
  font-size: 1.125rem;
}

.game-rules__list span {
  padding-top: 0.5rem;
}
</style>
