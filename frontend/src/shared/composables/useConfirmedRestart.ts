import { ref } from 'vue'

/**
 * Start a new practice game, but ask first (`visible` opens `NewGameConfirm`) when that would
 * drop a game in progress. `request` takes what `start` needs, such as a region or a grid size,
 * and keeps it until the player confirms.
 */
export function useConfirmedRestart<Args extends unknown[]>(
  needsConfirm: () => boolean,
  start: (...args: Args) => void,
) {
  const visible = ref(false)
  let waiting: Args | null = null

  function request(...args: Args) {
    if (!needsConfirm()) return start(...args)
    waiting = args
    visible.value = true
  }

  function confirm() {
    visible.value = false
    const args = waiting
    waiting = null
    if (args) start(...args)
  }

  return { visible, request, confirm }
}
