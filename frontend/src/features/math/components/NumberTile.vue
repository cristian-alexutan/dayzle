<!-- NumberTile: one number on the board. Computed numbers have a "new" badge. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'

import type { Tile } from '../composables/useMathBoard'

const props = defineProps<{
  tile: Tile
  selected?: boolean
  refused?: boolean
  /**
   * Counts the refusals that shake this tile (0: none). Each new count plays the shake once:
   * odd and even counts use two animations with different names, because the browser only
   * restarts an animation when its name changes.
   */
  shake?: number
  disabled?: boolean
}>()
defineEmits<{ select: [] }>()

const { t } = useI18n()

/** "200, rezultat calculat, selectat": each part is added through `math.tile.labelPart`. */
const label = computed(() =>
  [
    props.tile.computed && t('math.tile.computed'),
    props.selected && t('math.tile.selected'),
    props.refused && t('math.tile.refused'),
  ]
    .filter((part): part is string => Boolean(part))
    .reduce((label, part) => t('math.tile.labelPart', { label, part }), String(props.tile.value)),
)
</script>

<template>
  <AppButton
    class="number-tile"
    :class="{
      'number-tile--computed': tile.computed,
      'number-tile--selected': selected,
      'number-tile--refused': refused,
      'number-tile--shake-odd': shake && shake % 2 === 1,
      'number-tile--shake-even': shake && shake % 2 === 0,
    }"
    severity="secondary"
    :aria-label="label"
    :aria-pressed="selected ? 'true' : 'false'"
    :disabled="disabled"
    data-test="tile"
    @click="$emit('select')"
  >
    <i v-if="selected" class="number-tile__mark pi pi-check" aria-hidden="true" />
    <i v-else-if="refused" class="number-tile__mark pi pi-times-circle" aria-hidden="true" />
    <span v-if="tile.computed" class="number-tile__badge" aria-hidden="true">
      {{ t('math.tile.new') }}
    </span>
    <span>{{ tile.value }}</span>
  </AppButton>
</template>

<style scoped>
/* A white tile on a solid shadow; picked, it becomes a tilted sticker in Numărăl's purple. */
.number-tile {
  --tile-background: var(--dz-surface);
  --tile-color: var(--dz-text);
  --tile-border: var(--dz-border);
  --tile-shadow: var(--dz-border);
  --p-button-secondary-background: var(--tile-background);
  --p-button-secondary-hover-background: var(--tile-background);
  --p-button-secondary-active-background: var(--tile-background);
  --p-button-secondary-border-color: var(--tile-border);
  --p-button-secondary-hover-border-color: var(--tile-border);
  --p-button-secondary-active-border-color: var(--tile-border);
  --p-button-secondary-color: var(--tile-color);
  --p-button-secondary-hover-color: var(--tile-color);
  --p-button-secondary-active-color: var(--tile-color);
  position: relative;
  height: 5.25rem;
  border-width: 4px;
  border-radius: 24px;
  box-shadow: 0 6px 0 var(--tile-shadow);
  font-size: 1.875rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  transition:
    transform 0.15s,
    rotate 0.15s;
}

/* A number the player made: the game's page tint, with a "new" badge. */
.number-tile--computed {
  --tile-background: var(--dz-game-page);
  --tile-border: var(--dz-game-dot);
  --tile-shadow: var(--dz-game-dot);
}

.number-tile--selected {
  --tile-background: var(--dz-game);
  --tile-color: var(--dz-on-game);
  --tile-border: var(--dz-sticker-edge);
  --tile-shadow: var(--dz-game-shadow);
  rotate: -3deg;
  transform: translateY(-3px);
}

.number-tile--refused {
  --tile-color: var(--dz-accent-strong);
  --tile-border: var(--dz-accent-strong);
  --tile-shadow: var(--dz-accent);
}

.number-tile--shake-odd {
  animation: number-tile-shake 0.4s;
}

.number-tile--shake-even {
  animation: number-tile-shake-again 0.4s;
}

.number-tile__mark {
  position: absolute;
  top: 0.4rem;
  left: 0.5rem;
  font-size: 0.85rem;
}

.number-tile__badge {
  position: absolute;
  top: 0.4rem;
  right: 0.5rem;
  padding: 0 0.375rem;
  border-radius: 999px;
  background: var(--dz-game-strong);
  color: var(--dz-on-ink);
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.number-tile--selected .number-tile__badge {
  border: 1px solid currentColor;
  background: transparent;
  color: inherit;
}

/* The same shake twice, under two names: see the `shake` prop. */
@keyframes number-tile-shake {
  25% {
    transform: translateX(-6px) rotate(-2deg);
  }
  75% {
    transform: translateX(6px) rotate(2deg);
  }
}

@keyframes number-tile-shake-again {
  25% {
    transform: translateX(-6px) rotate(-2deg);
  }
  75% {
    transform: translateX(6px) rotate(2deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .number-tile {
    transition: none;
  }

  .number-tile--shake-odd,
  .number-tile--shake-even {
    animation: none;
  }
}
</style>
