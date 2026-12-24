<script setup lang="ts">
defineProps<{ word: string; selected: boolean; disabled?: boolean }>()
defineEmits<{ toggle: [] }>()
</script>

<template>
  <button
    type="button"
    class="board-word"
    :class="{ 'board-word--selected': selected }"
    :aria-pressed="selected ? 'true' : 'false'"
    :disabled="disabled"
    data-test="board-word"
    @click="$emit('toggle')"
  >
    {{ word }}
  </button>
</template>

<style scoped>
.board-word {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0;
  min-height: 4.5rem;
  padding: 0.5rem 0.25rem;
  border: 3px solid var(--dz-border);
  border-radius: 16px;
  background: var(--dz-surface);
  box-shadow: 0 4px 0 var(--dz-border);
  color: var(--dz-text);
  font: inherit;
  font-size: clamp(0.75rem, 2.8vw, 1rem);
  font-weight: 700;
  line-height: 1.1;
  overflow-wrap: anywhere;
  cursor: pointer;
  transition:
    transform 0.1s,
    box-shadow 0.1s;
}

.board-word:hover:not(:disabled) {
  border-color: var(--dz-game-dot);
}

.board-word:not(:disabled):active {
  box-shadow: 0 1px 0 var(--dz-border);
  transform: translateY(3px);
}

.board-word:focus-visible {
  outline: 3px solid var(--dz-link);
  outline-offset: 2px;
}

.board-word--selected {
  border-color: var(--dz-ink);
  background: var(--dz-ink);
  box-shadow: 0 4px 0 var(--dz-ink-shadow);
  color: var(--dz-on-ink);
}

.board-word:disabled {
  cursor: default;
}

@media (prefers-reduced-motion: reduce) {
  .board-word {
    transition: none;
  }
}
</style>
