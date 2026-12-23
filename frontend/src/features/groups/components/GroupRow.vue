<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import type { FoundGroup } from '../types'

defineProps<{ group: FoundGroup; missed?: boolean }>()

const { t } = useI18n()
</script>

<template>
  <li
    class="group-row"
    :class="[`group-row--${group.level}`, { 'group-row--missed': missed }]"
    :data-test="`group-${group.level}`"
  >
    <strong class="group-row__title">{{ group.title }}</strong>
    <span class="group-row__words">{{ group.words.join(', ') }}</span>
    <span v-if="missed" class="group-row__missed">{{ t('groups.missed') }}</span>
  </li>
</template>

<style scoped>
.group-row {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.125rem;
  padding: 0.875rem 1rem;
  border: 3px solid var(--row-shadow);
  border-radius: 18px;
  background: var(--row-color);
  box-shadow: 0 4px 0 var(--row-shadow);
  color: var(--dz-on-game);
  text-align: center;
  list-style: none;
}

.group-row--1 {
  --row-color: var(--dz-game-word);
  --row-shadow: var(--dz-game-word-shadow);
}

.group-row--2 {
  --row-color: var(--dz-game-geo);
  --row-shadow: var(--dz-game-geo-shadow);
}

.group-row--3 {
  --row-color: var(--dz-game-math);
  --row-shadow: var(--dz-game-math-shadow);
}

.group-row--4 {
  --row-color: var(--dz-game-trivia);
  --row-shadow: var(--dz-game-trivia-shadow);
}

.group-row__title {
  font-size: 1.0625rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.group-row__words {
  font-weight: 600;
}

.group-row--missed {
  opacity: 0.8;
}

.group-row__missed {
  font-size: 0.8125rem;
  font-weight: 600;
}
</style>
