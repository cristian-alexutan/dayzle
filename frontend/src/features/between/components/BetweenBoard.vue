<!--
  BetweenBoard: the words in alphabetical order around the secret's place: the first starting word
  and the guesses before the secret, the slot (the text field, or the secret once the game ends),
  then the guesses after it and the last starting word. Each word says how far the secret is.
-->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { BetweenBoardGame } from '../types'

const props = defineProps<{ game: BetweenBoardGame }>()

const { t, locale } = useI18n()

interface Row {
  word: string
  distance: string
  /** One of the two words the secret is known to be between. */
  closest: boolean
}

function words(count: number): string {
  return t('between.distance', { count: count.toLocaleString(locale.value) }, count)
}

/** A starting word is only about `range_side` words away: it is moved to a dictionary form. */
function startingRow(word: string): Row {
  return {
    word,
    distance: t('between.about', { distance: words(props.game.range_side) }),
    closest: false,
  }
}

function guessRows(position: 'before' | 'after'): Row[] {
  return props.game.guesses
    .filter((guess) => guess.position === position)
    .map((guess) => ({ word: guess.word, distance: words(guess.distance), closest: false }))
}

// Every guess is inside the range left by the one before it, so on each side they come closer
// and closer to the secret: already in order before it, and in reverse order after it.
const before = computed(() => {
  const rows = [startingRow(props.game.start), ...guessRows('before')]
  rows[rows.length - 1]!.closest = true
  return rows
})
const after = computed(() => {
  const rows = [...guessRows('after').reverse(), startingRow(props.game.end)]
  rows[0]!.closest = true
  return rows
})
</script>

<template>
  <div class="between-board">
    <ol class="between-board__side" :aria-label="t('between.before')" data-test="before">
      <li
        v-for="row in before"
        :key="row.word"
        class="between-board__row"
        :class="{ 'between-board__row--closest': row.closest }"
        data-test="row"
      >
        <span class="between-board__word">{{ row.word }}</span>
        <span class="between-board__distance">
          {{ row.distance }} <i class="pi pi-arrow-down" aria-hidden="true" />
        </span>
      </li>
    </ol>
    <div class="between-board__slot"><slot /></div>
    <ol class="between-board__side" :aria-label="t('between.after')" data-test="after">
      <li
        v-for="row in after"
        :key="row.word"
        class="between-board__row"
        :class="{ 'between-board__row--closest': row.closest }"
        data-test="row"
      >
        <span class="between-board__word">{{ row.word }}</span>
        <span class="between-board__distance">
          {{ row.distance }} <i class="pi pi-arrow-up" aria-hidden="true" />
        </span>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.between-board {
  display: grid;
  /* Not wider than the screen, even with the text field's own width. */
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
  width: min(100%, 30rem);
}

.between-board__side {
  display: grid;
  gap: 0.4rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.between-board__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.1rem 1rem;
  padding: 0.5rem 1rem;
  border-radius: 14px;
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-outline);
  color: var(--dz-text-muted);
}

/* The two words the secret is between stand out in the game's color. */
.between-board__row--closest {
  background: var(--dz-game);
  box-shadow: 0 3px 0 var(--dz-game-shadow);
  color: var(--dz-on-game);
}

.between-board__word {
  overflow-wrap: anywhere;
  font-size: 1.125rem;
  font-weight: 700;
}

.between-board__distance {
  margin-left: auto;
  font-size: 0.875rem;
  font-variant-numeric: tabular-nums;
}

.between-board__distance .pi {
  font-size: 0.75rem;
}
</style>
