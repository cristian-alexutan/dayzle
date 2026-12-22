<!-- WordTile: one letter box. Its color says how the letter did; `accent` reveals a missed word. -->
<script setup lang="ts">
import type { LetterColor } from '../types'

defineProps<{ letter: string; color?: LetterColor | 'accent' | null }>()
</script>

<template>
  <div
    class="word-tile"
    :class="[color && `word-tile--${color}`, letter && !color && 'word-tile--filled']"
  >
    {{ letter }}
  </div>
</template>

<style scoped>
/*
 * An empty tile is see-through with a tinted edge; a typed letter gets an ink edge; a guessed
 * letter is a sticker in its color, with a white edge and a solid shadow.
 */
.word-tile {
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 1;
  box-sizing: border-box;
  border: 3px solid var(--dz-game-dot, var(--dz-border));
  border-radius: 16px;
  background: var(--tile-background, var(--dz-tile-empty));
  box-shadow: 0 4px 0 var(--tile-shadow, transparent);
  color: var(--tile-color, var(--dz-text));
  font-size: 2rem;
  font-weight: 700;
  text-transform: uppercase;
}

.word-tile--filled {
  --tile-background: var(--dz-surface);
  --tile-shadow: var(--dz-border);
  border-color: var(--dz-ink);
}

.word-tile--correct,
.word-tile--present,
.word-tile--absent,
.word-tile--accent {
  border-color: var(--dz-sticker-edge);
}

.word-tile--correct {
  --tile-background: var(--dz-correct);
  --tile-color: var(--dz-on-correct);
  --tile-shadow: var(--dz-correct-shadow);
}

.word-tile--present {
  --tile-background: var(--dz-present);
  --tile-color: var(--dz-on-present);
  --tile-shadow: var(--dz-present-shadow);
}

.word-tile--absent {
  --tile-background: var(--dz-absent);
  --tile-color: var(--dz-on-absent);
  --tile-shadow: var(--dz-absent-shadow);
}

.word-tile--accent {
  --tile-background: var(--dz-accent);
  --tile-color: var(--dz-on-accent);
  --tile-shadow: var(--dz-game-trivia-shadow);
}
</style>
