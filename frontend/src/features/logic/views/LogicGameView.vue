<!-- LogicGameView: the daily Logic game (Sunspots), or a subscriber's practice on a generated
     grid of the size they choose, inside the shared game frame. -->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSelect from '@/shared/components/AppSelect.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import GameActionButton from '@/shared/components/GameActionButton.vue'
import GameShell from '@/shared/components/GameShell.vue'
import GiveUpButton from '@/shared/components/GiveUpButton.vue'
import LockedPage from '@/shared/components/LockedPage.vue'
import NewGameConfirm from '@/shared/components/NewGameConfirm.vue'
import { useConfirmedRestart } from '@/shared/composables/useConfirmedRestart'
import { useGameDay } from '@/shared/composables/useGameDay'
import { lockedVariantFor } from '@/shared/utils/lockedVariant'
import { useTimer } from '@/shared/composables/useTimer'

import {
  dailySource,
  errorCode,
  practiceSource,
  useCellMutation,
  useClearMutation,
  useGiveUpMutation,
  useHintMutation,
  useLogicGameQuery,
  useLogicHeartbeat,
  useNewPracticeMutation,
} from '../api/queries'
import LogicBoard from '../components/LogicBoard.vue'
import LogicResult from '../components/LogicResult.vue'
import LogicToolbar from '../components/LogicToolbar.vue'
import LogicTutorial from '../components/LogicTutorial.vue'
import { sameCell } from '../board'
import { useBoardState } from '../composables/useBoardState'
import { useConflicts } from '../composables/useConflicts'
import { type Cell, type CellContent, PRACTICE_SIZES, type PracticeSize } from '../types'

const props = defineProps<{ practice?: boolean }>()

const DAY = useGameDay()
const ERROR_MS = 2500
const NOTICE_MS = 3000
/** A moment to see the last sun on the board before the result opens. */
const RESULT_DELAY_MS = 600
const TUTORIAL_SEEN_KEY = 'dayzle.logic.tutorialSeen'

const { t } = useI18n()

function tutorialSeen(): boolean {
  try {
    return localStorage.getItem(TUTORIAL_SEEN_KEY) === 'yes'
  } catch {
    return true
  }
}

function rememberTutorialSeen() {
  try {
    localStorage.setItem(TUTORIAL_SEEN_KEY, 'yes')
  } catch {
    // Not remembered, e.g. in a private window: the tutorial just opens again next time.
  }
}

// The first time, the rules open before the game is loaded: loading it starts the clock, so
// reading them doesn't count as play time.
const started = ref(tutorialSeen())
const tutorialVisible = ref(!started.value)

watch(tutorialVisible, (visible) => {
  if (visible || started.value) return
  started.value = true
  rememberTutorialSeen()
})

const source = props.practice ? practiceSource : dailySource(DAY)
const query = useLogicGameQuery(source, started)
const game = computed(() => query.data.value)
const inProgress = computed(() => game.value?.status === 'in_progress')
const finished = computed(() => game.value?.status === 'completed')
const lockedVariant = computed(() => lockedVariantFor(errorCode(query.error.value)))
const noPuzzle = computed(() => errorCode(query.error.value) === 'no_puzzle')
const title = computed(() => t(props.practice ? 'logic.practice.title' : 'logic.title'))
const giveUpVisible = ref(false)
// Reading the rules again in the middle of a game pauses the clock too, and so does the
// give-up question.
/** A new grid mid-game drops the board, so the player is asked first once they've played. */
const {
  visible: newGameVisible,
  request: requestNewGame,
  confirm: confirmNewGame,
} = useConfirmedRestart(() => {
  const played = game.value
  return (
    inProgress.value &&
    !!played &&
    (played.suns.length > 0 || played.marks.length > 0 || played.hints.length > 0)
  )
}, startNewGrid)
const playing = computed(
  () => inProgress.value && !tutorialVisible.value && !giveUpVisible.value && !newGameVisible.value,
)

useLogicHeartbeat(source, playing)
const elapsedMs = useTimer(() => game.value?.elapsed_ms ?? 0, playing)

const conflicts = useConflicts()
const errorMessage = ref<string | null>(null)
let errorTimer: ReturnType<typeof setTimeout> | undefined

function onError(error: unknown) {
  // Finished in another tab, or the subscription ended: the board is loaded again and shows it.
  const code = errorCode(error)
  if (code === 'already_played' || lockedVariantFor(code)) return
  errorMessage.value = t('logic.errors.generic')
  clearTimeout(errorTimer)
  errorTimer = setTimeout(() => (errorMessage.value = null), ERROR_MS)
}

const cellMutation = useCellMutation(source, {
  onRejected: (cell, conflicting) => {
    board.forget(cell)
    conflicts.show(cell, conflicting)
  },
  onError,
})
const clearMutation = useClearMutation(source, { onError })

const isHinted = (cell: [number, number]) =>
  game.value?.hints.some((hint) => sameCell(hint, cell)) ?? false

/** A friendly message, such as when every row already has its sun or a hint. */
const notice = ref<string | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined

const hintMutation = useHintMutation(source, {
  onError: (error) => {
    if (errorCode(error) !== 'nothing_to_hint') return onError(error)
    notice.value = t('logic.hint.nothingLeft')
    clearTimeout(noticeTimer)
    noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
  },
})

const giveUpMutation = useGiveUpMutation(source, { onError })

/** Why the last new practice grid couldn't be made. */
const practiceError = ref<string | null>(null)

const newGrid = useNewPracticeMutation({
  onError: (error) => {
    const code = errorCode(error)
    if (lockedVariantFor(code)) return
    practiceError.value = t(code === 'no_puzzle' ? 'logic.practice.noGrid' : 'logic.errors.generic')
  },
})

const sizeOptions = computed(() =>
  PRACTICE_SIZES.map((size) => ({ size, label: t('logic.practice.sizeOption', { size }) })),
)

/** A new practice grid: of another size when the player picks one, else of the same size. */
function startNewGrid(size?: PracticeSize) {
  practiceError.value = null
  newGrid.mutate(size, {
    onSuccess: () => {
      clearTimeout(resultTimer)
      resultVisible.value = false
      board.clearHistory()
    },
  })
}

const board = useBoardState({
  game,
  disabled: () => !inProgress.value || giveUpMutation.isPending.value || newGrid.isPending.value,
  change: (change) => cellMutation.mutate(change),
})

/** What a cell shows: the player's board, or the solution once they gave up. */
function contentOf(cell: Cell): CellContent {
  const solution = game.value?.given_up ? game.value.solution : null
  if (!solution) return board.contentOf(cell)
  return solution.some((sun) => sameCell(sun, cell)) ? 'sun' : 'empty'
}

function clearBoard() {
  board.clearHistory()
  clearMutation.mutate()
}

const resultVisible = ref(false)
let resultTimer: ReturnType<typeof setTimeout> | undefined

// The result opens by itself: right away when a finished game loads, a moment after the last
// sun when the player has just finished it.
watch(
  () => game.value?.status,
  (status, previous) => {
    if (status !== 'completed') return
    if (previous !== 'in_progress') resultVisible.value = true
    else resultTimer = setTimeout(() => (resultVisible.value = true), RESULT_DELAY_MS)
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  clearTimeout(errorTimer)
  clearTimeout(noticeTimer)
  clearTimeout(resultTimer)
})
</script>

<template>
  <GameShell :title="title">
    <template v-if="inProgress || (practice && game)" #actions>
      <GameActionButton
        v-if="practice"
        :label="t('logic.practice.newGrid')"
        icon="pi pi-sync"
        :loading="newGrid.isPending.value"
        :disabled="giveUpMutation.isPending.value || hintMutation.isPending.value"
        data-test="new-grid"
        @click="requestNewGame()"
      />
      <NewGameConfirm v-if="practice" v-model:visible="newGameVisible" @confirm="confirmNewGame" />
      <GameActionButton
        v-if="inProgress"
        :label="t('logic.hint.label')"
        icon="pi pi-lightbulb"
        :loading="hintMutation.isPending.value"
        :disabled="giveUpMutation.isPending.value"
        data-test="hint"
        @click="hintMutation.mutate()"
      />
      <GiveUpButton
        v-if="inProgress"
        v-model:visible="giveUpVisible"
        :loading="giveUpMutation.isPending.value"
        @confirm="giveUpMutation.mutate()"
      />
    </template>
    <AppSpinner v-if="query.isPending.value" :aria-label="t('logic.loading')" />
    <AppMessage v-else-if="noPuzzle" severity="info" data-test="no-puzzle">
      {{ t(practice ? 'logic.practice.noGrid' : 'logic.noPuzzle') }}
    </AppMessage>
    <LockedPage
      v-else-if="lockedVariant"
      :variant="lockedVariant"
      :message="practice ? t(`common.practice.locked.${lockedVariant}`) : undefined"
    />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('logic.errors.generic')"
      retryable
      @retry="query.refetch()"
    />
    <template v-else-if="game">
      <div v-if="practice" class="logic-game__practice" data-test="practice-bar">
        <label for="logic-practice-size">{{ t('logic.practice.size') }}</label>
        <AppSelect
          input-id="logic-practice-size"
          :model-value="game.size"
          :options="sizeOptions"
          option-label="label"
          option-value="size"
          :disabled="
            newGrid.isPending.value ||
            hintMutation.isPending.value ||
            giveUpMutation.isPending.value
          "
          data-test="practice-size"
          @update:model-value="requestNewGame"
        />
      </div>
      <p
        v-if="practiceError"
        class="logic-game__practice-error"
        role="alert"
        data-test="practice-error"
      >
        {{ practiceError }}
      </p>
      <LogicToolbar
        :elapsed-ms="elapsedMs"
        :mistakes="game.mistakes"
        :can-undo="board.canUndo.value"
        :can-clear="!board.isEmpty.value"
        :playing="inProgress"
        @undo="board.undo"
        @clear="clearBoard"
        @help="tutorialVisible = true"
      />
      <div class="logic-game__message" aria-live="polite">
        <AppMessage v-if="errorMessage" severity="error" size="small" data-test="error">
          {{ errorMessage }}
        </AppMessage>
        <AppMessage v-else-if="notice" severity="info" size="small" data-test="hint-notice">
          {{ notice }}
        </AppMessage>
      </div>
      <LogicBoard
        :regions="game.regions"
        :content-of="contentOf"
        :is-rejected="conflicts.isRejected"
        :is-conflict="conflicts.isConflict"
        :is-hinted="isHinted"
        :disabled="!inProgress"
        @tap="board.tap"
      />
      <template v-if="finished">
        <AppButton
          v-if="!resultVisible"
          class="logic-game__see-result"
          :label="t('logic.result.see')"
          icon="pi pi-trophy"
          rounded
          raised
          data-test="see-result"
          @click="resultVisible = true"
        />
        <AppButton
          v-if="practice"
          class="logic-game__see-result"
          :label="t('logic.practice.playAgain')"
          icon="pi pi-refresh"
          rounded
          severity="secondary"
          :loading="newGrid.isPending.value"
          data-test="play-again"
          @click="startNewGrid()"
        />
        <LogicResult
          v-model:visible="resultVisible"
          :game="game"
          :practice="practice"
          :starting="newGrid.isPending.value"
          @play-again="startNewGrid()"
        />
      </template>
    </template>
    <LogicTutorial v-model:visible="tutorialVisible" />
  </GameShell>
</template>

<style scoped>
/* Space kept for the message, so the board doesn't move when one appears. */
.logic-game__message {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 1.75rem;
  margin-block: -0.5rem;
}

.logic-game__practice {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  font-weight: 600;
}

.logic-game__practice-error {
  margin: 0;
  color: var(--dz-accent-strong);
  font-weight: 600;
}

.logic-game__see-result {
  padding-inline: 1.5rem;
  font-weight: 600;
}
</style>
