<!-- LogicBoard: the colored N × N grid. Thick lines separate the regions. -->
<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { Cell, CellContent } from '../types'
import LogicCell from './LogicCell.vue'

const props = defineProps<{
  regions: number[][]
  contentOf: (cell: Cell) => CellContent
  isRejected: (cell: Cell) => boolean
  isConflict: (cell: Cell) => boolean
  isHinted: (cell: Cell) => boolean
  disabled?: boolean
}>()

defineEmits<{ tap: [cell: Cell] }>()

const { t } = useI18n()

const size = computed(() => props.regions.length)

const cells = computed(() =>
  props.regions.flatMap((row, r) =>
    row.map((region, c) => ({
      cell: [r, c] as Cell,
      region,
      edges: {
        top: r === 0 || props.regions[r - 1]![c] !== region,
        right: c === row.length - 1 || row[c + 1] !== region,
        bottom: r === props.regions.length - 1 || props.regions[r + 1]![c] !== region,
        left: c === 0 || row[c - 1] !== region,
      },
    })),
  ),
)

function label([row, col]: Cell) {
  const content = props.contentOf([row, col])
  const text = t(`logic.cell.${content}`, { row: row + 1, col: col + 1 })
  return props.isHinted([row, col]) ? `${text}, ${t('logic.cell.hinted')}` : text
}
</script>

<template>
  <div
    class="logic-board"
    role="grid"
    :aria-label="t('logic.board')"
    :style="{ gridTemplateColumns: `repeat(${size}, 1fr)` }"
  >
    <LogicCell
      v-for="{ cell, region, edges } in cells"
      :key="`${cell[0]}-${cell[1]}`"
      :region="region"
      :edges="edges"
      :content="contentOf(cell)"
      :rejected="isRejected(cell)"
      :conflict="isConflict(cell)"
      :hinted="isHinted(cell)"
      :label="label(cell)"
      :disabled="disabled"
      @tap="$emit('tap', cell)"
    />
  </div>
</template>

<style scoped>
/* The grid is a sticker too: a thick ink frame on a solid shadow in Sunspots' yellow. */
.logic-board {
  display: grid;
  width: min(100%, 28.75rem);
  border: 4px solid var(--dz-region-edge);
  border-radius: 22px;
  overflow: hidden;
  box-shadow:
    0 8px 0 var(--dz-game-shadow, var(--dz-border)),
    var(--dz-shadow-lift);
}
</style>
