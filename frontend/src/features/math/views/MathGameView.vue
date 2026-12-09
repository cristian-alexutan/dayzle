<!-- MathGameView: the daily Math game, or a subscriber's practice, inside the shared game frame. -->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import GameActionButton from '@/shared/components/GameActionButton.vue'
import GameShell from '@/shared/components/GameShell.vue'
import GiveUpButton from '@/shared/components/GiveUpButton.vue'
import HowToPlay from '@/shared/components/HowToPlay.vue'
import LockedPage from '@/shared/components/LockedPage.vue'
import NewGameConfirm from '@/shared/components/NewGameConfirm.vue'
import { useConfirmedRestart } from '@/shared/composables/useConfirmedRestart'
import { useGameDay } from '@/shared/composables/useGameDay'
import { lockedVariantFor } from '@/shared/utils/lockedVariant'
import { formatGameDay } from '@/shared/utils/formatGameDay'

import {
  errorCode,
  useGiveUpMutation,
  useHintMutation,
  useMathGameQuery,
  useMathHeartbeat,
  useNewPracticeMutation,
  usePracticeGiveUpMutation,
  usePracticeHintMutation,
  usePracticeQuery,
  usePracticeSaveMutation,
  usePracticeSubmitMutation,
  useSaveProgressMutation,
  useSubmitMutation,
} from '../api/queries'
import FloatingPi from '../components/FloatingPi.vue'
import GlitchOverlay from '../components/GlitchOverlay.vue'
import JugglingHands from '../components/JugglingHands.vue'
import MathResult from '../components/MathResult.vue'
import MathTarget from '../components/MathTarget.vue'
import NumberTile from '../components/NumberTile.vue'
import OperatorPicker from '../components/OperatorPicker.vue'
import StepHistory from '../components/StepHistory.vue'
import StepList from '../components/StepList.vue'
import { useEasterEggs } from '../composables/useEasterEggs'
import { closestSoFar, useMathBoard } from '../composables/useMathBoard'
import { OPERATOR_SYMBOLS, type MathBoardGame, type StepInput } from '../types'

const props = defineProps<{ practice?: boolean }>()

const DAY = useGameDay()
const SHAKE_MS = 400

const { t, locale } = useI18n()

const query = props.practice ? usePracticeQuery() : useMathGameQuery(DAY)
const save = props.practice ? usePracticeSaveMutation() : useSaveProgressMutation(DAY)
const submit = props.practice ? usePracticeSubmitMutation() : useSubmitMutation(DAY)
const hint = props.practice ? usePracticeHintMutation() : useHintMutation(DAY)
const giveUp = props.practice ? usePracticeGiveUpMutation() : useGiveUpMutation(DAY)
const newPuzzle = useNewPracticeMutation()

const game = computed<MathBoardGame | undefined>(() => query.data.value)
const inProgress = computed(() => game.value?.status === 'in_progress')
const finished = computed(() => game.value?.status === 'completed')
const lockedVariant = computed(() => lockedVariantFor(errorCode(query.error.value)))
const noPuzzle = computed(() => errorCode(query.error.value) === 'no_puzzle')
const boardDisabled = computed(
  () =>
    !inProgress.value ||
    save.isPending.value ||
    submit.isPending.value ||
    hint.isPending.value ||
    giveUp.isPending.value ||
    newPuzzle.isPending.value,
)

const giveUpVisible = ref(false)

// The clock doesn't run while the rules ("?") or the give-up question are open.
const rulesVisible = ref(false)
useMathHeartbeat(
  DAY,
  () => !props.practice && inProgress.value && !rulesVisible.value && !giveUpVisible.value,
)

const steps = computed(() => game.value?.steps ?? [])

const { tiles, firstId, operator, refusal, selectTile, selectOperator } = useMathBoard({
  numbers: () => game.value?.numbers ?? [],
  steps,
  disabled: boardDisabled,
  onStep: (step: StepInput) => saveSteps([...steps.value, step]),
})

/** Only while playing: once the game ends, the result shows the final number instead. */
const closestText = computed(() => {
  const closest =
    game.value && inProgress.value ? closestSoFar(tiles.value, game.value.target) : null
  return closest === null ? '' : t('math.closest', { value: closest })
})
/** Undo, reset and finish all need at least one step, and nothing else on its way. */
const canChange = computed(() => !boardDisabled.value && steps.value.length > 0)

/** Shown when the server refuses a step the browser accepted, e.g. after a change elsewhere. */
const serverError = ref<string | null>(null)

/**
 * After a refused save or finish the board is reloaded, so the next action builds on the
 * server's steps rather than on a stale copy (another tab, or a page left open past midnight).
 * Finished in another tab, or the subscription ended: the reload shows that instead of an error.
 */
function onRefused(error: Error, refusedMessage: string) {
  const code = errorCode(error)
  if (code !== 'already_played' && !lockedVariantFor(code))
    serverError.value = t(code === 'invalid_step' ? refusedMessage : 'math.errors.generic')
  query.refetch()
}

/** The steps of the solution that hints have shown so far, saved with the game. */
const hintSteps = computed(() => game.value?.hint_steps ?? [])

/** A friendly message, such as when the whole solution is already shown. */
const hintNotice = ref<string | null>(null)

function takeHint() {
  serverError.value = null
  hintNotice.value = null
  hint.mutate(undefined, {
    onError: (error) => {
      if (errorCode(error) === 'nothing_to_hint') hintNotice.value = t('math.hint.nothingLeft')
      else onRefused(error, 'math.refused.server')
    },
  })
}

function confirmGiveUp() {
  serverError.value = null
  giveUp.mutate(undefined, {
    onError: (error) => onRefused(error, 'math.errors.generic'),
  })
}

const eggs = useEasterEggs()

/**
 * How many steps the board will have once a new step is saved, or null. Only that step can play
 * an easter egg: steps restored on load, an undo or a reset never do.
 */
let awaitedSteps: number | null = null

/**
 * A step, an undo and a reset all save the whole list of steps: the server replays it from the
 * starting numbers and sends the board back.
 */
function saveSteps(next: StepInput[]) {
  serverError.value = null
  awaitedSteps = next.length > steps.value.length ? next.length : null
  save.mutate(next, {
    onError: (error) => {
      awaitedSteps = null
      onRefused(error, 'math.refused.server')
    },
  })
}

watch(steps, (now) => {
  const step = now[now.length - 1]
  if (step && now.length === awaitedSteps) eggs.celebrate(step)
  awaitedSteps = null
})

/** End the game with the computed number closest to the target; the server picks and scores it. */
function finish() {
  serverError.value = null
  submit.mutate(steps.value, { onError: (error) => onRefused(error, 'math.errors.finish') })
}

const message = computed(() => {
  if (refusal.value) {
    const { left, op, right } = refusal.value.step
    const step = `${left} ${OPERATOR_SYMBOLS[op]} ${right}`
    return t(`math.refused.${refusal.value.reason}`, { step })
  }
  return serverError.value
})

// Picking a new number starts a new try. A reload that clears the picks keeps the message.
watch(firstId, (id) => {
  if (id !== null) serverError.value = null
})

/** The refused tile and a count that grows with each refusal, so every refusal shakes again. */
const shake = ref<{ tileId: string; count: number } | null>(null)
let shakeCount = 0
let shakeTimer: ReturnType<typeof setTimeout> | undefined
watch(refusal, (current) => {
  if (!current) return
  shakeCount += 1
  shake.value = { tileId: current.tileId, count: shakeCount }
  clearTimeout(shakeTimer)
  shakeTimer = setTimeout(() => (shake.value = null), SHAKE_MS)
})

/** "Puzzle-ul zilei · sâmbătă, 7 noiembrie": the puzzle's day, in the player's language. */
const subtitle = computed(() =>
  game.value && 'date' in game.value
    ? t('math.subtitle', { date: formatGameDay(game.value.date, locale.value) })
    : '',
)
const title = computed(() => (props.practice ? t('math.practice.title') : t('math.title')))

// The result opens by itself when the game ends, or right away when a finished game loads.
// The step that ends the game may also play an easter egg: the result waits for it to finish.
const resultVisible = ref(false)
let resultTimer: ReturnType<typeof setTimeout> | undefined
let stopWaitingForEgg: (() => void) | undefined
watch(
  finished,
  (isFinished) => {
    if (!isFinished) return
    // One tick later, so the finishing step's egg (started by the steps watcher) is known.
    resultTimer = setTimeout(() => {
      if (eggs.active.value === null) {
        resultVisible.value = true
        return
      }
      stopWaitingForEgg = watch(eggs.active, (egg) => {
        if (egg !== null) return
        stopWaitingForEgg?.()
        resultVisible.value = true
      })
    }, 0)
  },
  { immediate: true },
)

function startNewPuzzle() {
  serverError.value = null
  newPuzzle.mutate(undefined, {
    onSuccess: () => {
      clearTimeout(resultTimer)
      stopWaitingForEgg?.()
      resultVisible.value = false
    },
    onError: (error) => onRefused(error, 'math.errors.generic'),
  })
}

/** A new game mid-game drops the board, so the player is asked first once they've played. */
const {
  visible: newGameVisible,
  request: requestNewGame,
  confirm: confirmNewGame,
} = useConfirmedRestart(
  () => inProgress.value && (steps.value.length > 0 || hintSteps.value.length > 0),
  startNewPuzzle,
)

onBeforeUnmount(() => {
  clearTimeout(shakeTimer)
  clearTimeout(resultTimer)
  stopWaitingForEgg?.()
})
</script>

<template>
  <GameShell :title="title">
    <template #actions>
      <GameActionButton
        v-if="practice && game"
        :label="t('math.practice.newPuzzle')"
        icon="pi pi-sync"
        :loading="newPuzzle.isPending.value"
        :disabled="
          save.isPending.value ||
          submit.isPending.value ||
          hint.isPending.value ||
          giveUp.isPending.value
        "
        data-test="new-puzzle"
        @click="requestNewGame()"
      />
      <NewGameConfirm v-if="practice" v-model:visible="newGameVisible" @confirm="confirmNewGame" />
      <GameActionButton
        v-if="inProgress"
        :label="t('math.hint.label')"
        icon="pi pi-lightbulb"
        :loading="hint.isPending.value"
        :disabled="save.isPending.value || submit.isPending.value || giveUp.isPending.value"
        data-test="hint"
        @click="takeHint"
      />
      <GiveUpButton
        v-if="inProgress"
        v-model:visible="giveUpVisible"
        :loading="giveUp.isPending.value"
        :disabled="save.isPending.value || submit.isPending.value || hint.isPending.value"
        @confirm="confirmGiveUp"
      />
      <HowToPlay v-model:visible="rulesVisible" game="math" />
    </template>
    <AppSpinner v-if="query.isPending.value" :aria-label="t('math.loading')" />
    <AppMessage v-else-if="noPuzzle" severity="info" data-test="no-puzzle">
      {{ t('math.noPuzzle') }}
    </AppMessage>
    <LockedPage
      v-else-if="lockedVariant"
      :variant="lockedVariant"
      :message="practice ? t(`common.practice.locked.${lockedVariant}`) : undefined"
    />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('math.errors.generic')"
      retryable
      @retry="query.refetch()"
    />
    <template v-else-if="game">
      <p v-if="subtitle" class="math-game__subtitle" data-test="subtitle">{{ subtitle }}</p>
      <MathTarget :target="game.target" />
      <div class="math-game__board" data-test="board">
        <div
          class="math-game__tiles"
          :class="{ 'math-game__tiles--glitch': eggs.active.value === 'glitch' }"
          role="group"
          :aria-label="t('math.numbers')"
        >
          <NumberTile
            v-for="tile in tiles"
            :key="tile.id"
            :tile="tile"
            :selected="firstId === tile.id"
            :refused="refusal?.tileId === tile.id"
            :shake="shake?.tileId === tile.id ? shake.count : 0"
            :disabled="boardDisabled"
            @select="selectTile(tile.id)"
          />
        </div>
        <OperatorPicker
          :selected="operator"
          :disabled="boardDisabled"
          :juggling="eggs.active.value === 'operators'"
          @choose="selectOperator"
        />
        <JugglingHands v-if="eggs.active.value === 'hands'" data-test="egg-hands" />
        <GlitchOverlay v-if="eggs.active.value === 'glitch'" data-test="egg-glitch" />
        <FloatingPi v-if="eggs.active.value === 'pi'" data-test="egg-pi" />
      </div>
      <p v-if="message" class="math-game__refusal" role="alert" data-test="refusal">
        <i class="pi pi-exclamation-circle" aria-hidden="true" />
        <span>{{ message }}</span>
      </p>
      <p v-if="hintNotice" class="math-game__hint" role="status" data-test="hint-notice">
        <i class="pi pi-lightbulb" aria-hidden="true" />
        <span>{{ hintNotice }}</span>
      </p>
      <section
        v-if="inProgress && hintSteps.length"
        class="math-game__hint-steps"
        data-test="hint-steps"
      >
        <h3 class="math-game__hint-heading">
          <i class="pi pi-lightbulb" aria-hidden="true" />
          {{ t('math.hint.steps') }}
        </h3>
        <StepList :steps="hintSteps" />
      </section>
      <p v-if="closestText" class="math-game__closest" aria-hidden="true" data-test="closest">
        {{ closestText }}
      </p>
      <!-- Always in the page, so screen readers announce every change of the closest number. -->
      <p class="math-game__announce" aria-live="polite" data-test="closest-announce">
        {{ closestText }}
      </p>
      <StepHistory :steps="steps" :max-steps="game.max_steps" />
      <div v-if="inProgress" class="math-game__controls">
        <AppButton
          :label="t('math.undo')"
          icon="pi pi-undo"
          severity="secondary"
          outlined
          :disabled="!canChange"
          data-test="undo"
          @click="saveSteps(steps.slice(0, -1))"
        />
        <AppButton
          :label="t('math.reset')"
          icon="pi pi-refresh"
          severity="secondary"
          text
          :disabled="!canChange"
          data-test="reset"
          @click="saveSteps([])"
        />
        <AppButton
          class="math-game__finish"
          :label="t('math.finish')"
          icon="pi pi-check"
          :disabled="!canChange"
          data-test="finish"
          @click="finish"
        />
      </div>
      <AppButton
        v-if="finished && !resultVisible"
        class="math-game__see-result"
        :label="t('math.result.see')"
        icon="pi pi-trophy"
        rounded
        raised
        data-test="see-result"
        @click="resultVisible = true"
      />
      <AppButton
        v-if="finished && practice"
        class="math-game__see-result"
        :label="t('math.practice.playAgain')"
        icon="pi pi-sync"
        rounded
        severity="secondary"
        :loading="newPuzzle.isPending.value"
        data-test="play-again"
        @click="startNewPuzzle"
      />
      <MathResult
        v-if="finished"
        v-model:visible="resultVisible"
        :game="game"
        :practice="practice"
        @play-again="startNewPuzzle"
      />
    </template>
  </GameShell>
</template>

<style scoped>
.math-game__subtitle {
  margin: -0.5rem 0 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
}

/* The tiles and operators, with room for an easter egg on top of them. */
.math-game__board {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  width: 100%;
}

.math-game__tiles {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.75rem;
  width: 100%;
}

/* The 404 easter egg: the tiles jump sideways, a few pixels at a time. */
.math-game__tiles--glitch {
  animation: math-game-glitch 0.4s steps(1, end) 4;
}

@keyframes math-game-glitch {
  0% {
    transform: translateX(8px);
  }
  25% {
    transform: translateX(-12px);
  }
  50% {
    transform: translateX(6px);
  }
  75% {
    transform: translateX(-10px);
  }
  100% {
    transform: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .math-game__tiles--glitch {
    animation: none;
  }
}

.math-game__hint-steps {
  width: 100%;
}

.math-game__hint-heading {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0 0 0.4rem;
  color: var(--dz-primary-strong);
  font-size: 0.95rem;
}

/* The hint's notice: the theme's green, like other notices. */
.math-game__hint {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0;
  color: var(--dz-primary-strong);
  font-size: 0.95rem;
  font-weight: 600;
}

.math-game__closest {
  margin: 0;
  font-weight: 700;
}

.math-game__controls {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  width: 100%;
}

.math-game__finish {
  grid-column: 1 / -1;
}

.math-game__see-result {
  align-self: center;
}

/* Read by screen readers, hidden on screen (the visible line above shows the same text). */
.math-game__announce {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}

.math-game__refusal {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  width: 100%;
  margin: 0;
  color: var(--dz-accent-strong);
  font-size: 0.95rem;
  font-weight: 600;
}
</style>
