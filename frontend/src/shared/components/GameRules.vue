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
.game-rules {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.game-rules__heading {
  margin: 0.25rem 0 0;
  font-weight: 700;
}

.game-rules__list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.game-rules__list li {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
}

.game-rules__list i {
  margin-top: 0.2rem;
  color: var(--dz-primary);
}
</style>
