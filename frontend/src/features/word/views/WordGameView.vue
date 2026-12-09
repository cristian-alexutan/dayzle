<!-- WordGameView: the daily Word game, or a subscriber's practice, inside the shared game frame. -->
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
import LockedPage from '@/shared/components/LockedPage.vue'
import NewGameConfirm from '@/shared/components/NewGameConfirm.vue'
import { useConfirmedRestart } from '@/shared/composables/useConfirmedRestart'
import { useGameDay } from '@/shared/composables/useGameDay'
import { lockedVariantFor } from '@/shared/utils/lockedVariant'
import HowToPlay from '@/shared/components/HowToPlay.vue'

import {
  errorCode,
  useGiveUpMutation,
  useGuessMutation,
  useHintMutation,
  useNewPracticeMutation,
  usePracticeGiveUpMutation,
  usePracticeGuessMutation,
  usePracticeHintMutation,
  usePracticeQuery,
  useWordGameQuery,
  useWordHeartbeat,
} from '../api/queries'
import WordBoard from '../components/WordBoard.vue'
import WordKeyboard from '../components/WordKeyboard.vue'
import WordResult from '../components/WordResult.vue'
import WordTile from '../components/WordTile.vue'
import { useGuessInput } from '../composables/useGuessInput'
import { useKeyboardState } from '../composables/useKeyboardState'
import type { WordBoardGame } from '../types'

const props = defineProps<{ practice?: boolean }>()

const DAY = useGameDay()
const REJECTION_MS = 2000
const NOTICE_MS = 3000
const SHAKE_MS = 400
/** Long enough for the last tile of a 5-letter row to finish flipping. */
const REVEAL_MS = 1500

const { t } = useI18n()

const query = props.practice ? usePracticeQuery() : useWordGameQuery(DAY)
const guess = props.practice ? usePracticeGuessMutation() : useGuessMutation(DAY)
const hint = props.practice ? usePracticeHintMutation() : useHintMutation(DAY)
const giveUp = props.practice ? usePracticeGiveUpMutation() : useGiveUpMutation(DAY)
const newWord = useNewPracticeMutation()

const game = computed<WordBoardGame | undefined>(() => query.data.value)
const guesses = computed(() => game.value?.guesses ?? [])
const hints = computed(() => game.value?.hints ?? [])
const inProgress = computed(() => game.value?.status === 'in_progress')
const finished = computed(() => game.value?.status === 'completed')

const rulesSections = computed(() => [
  {
    heading: t('common.howToPlay.rulesHeading'),
    rules: [
      { icon: 'pi pi-pencil', text: t('word.rules.guess') },
      { icon: 'pi pi-palette', text: t('word.rules.colors') },
    ],
  },
  {
    heading: t('common.howToPlay.scoringHeading'),
    rules: [
      { icon: 'pi pi-star', text: t('word.rules.score') },
      {
        icon: 'pi pi-lightbulb',
        text: t('word.rules.hint', { points: game.value?.hint_penalty }),
      },
    ],
  },
])

const lockedVariant = computed(() => lockedVariantFor(errorCode(query.error.value)))
const noPuzzle = computed(() => errorCode(query.error.value) === 'no_puzzle')
const title = computed(() => (props.practice ? t('word.practice.title') : t('word.title')))

// The rules open by themselves the first time a player sees an unfinished game (HowToPlay
// remembers it); a finished game shows only its result.
const rulesVisible = ref(false)
const giveUpVisible = ref(false)

/** A request is on its way, so the board takes no other action until it comes back. */
const busy = computed(
  () =>
    guess.isPending.value ||
    hint.isPending.value ||
    giveUp.isPending.value ||
    newWord.isPending.value,
)

// The clock doesn't run while the rules or the give-up question are open.
useWordHeartbeat(
  DAY,
  () => !props.practice && inProgress.value && !rulesVisible.value && !giveUpVisible.value,
)

const input = useGuessInput({
  length: () => game.value?.word_length ?? 0,
  disabled: () => !inProgress.value || busy.value || rulesVisible.value || giveUpVisible.value,
  onSubmit: submit,
})
const keyColors = useKeyboardState(guesses, hints)

const revealRow = ref<number | null>(null)
const rejection = ref<string | null>(null)
const shake = ref(false)
let rejectionTimer: ReturnType<typeof setTimeout> | undefined
let shakeTimer: ReturnType<typeof setTimeout> | undefined

/** A friendly message, such as when a hint has nothing left to reveal. */
const notice = ref<string | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined

const resultVisible = ref(false)
let resultTimer: ReturnType<typeof setTimeout> | undefined

// The result opens by itself: right away when a finished game loads, after the flip when the
// player has just finished it.
watch(
  finished,
  (isFinished) => {
    if (!isFinished) return
    resultTimer = setTimeout(
      () => (resultVisible.value = true),
      revealRow.value === null ? 0 : REVEAL_MS,
    )
  },
  { immediate: true },
)

/** The game changed on the server (finished in another tab, or the subscription ended), so
 * reload it instead of showing an error. */
function reloadsGame(error: unknown) {
  const code = errorCode(error)
  if (code !== 'already_played' && !lockedVariantFor(code)) return false
  query.refetch()
  return true
}

function reject(message: string) {
  rejection.value = message
  shake.value = true
  clearTimeout(rejectionTimer)
  clearTimeout(shakeTimer)
  rejectionTimer = setTimeout(() => (rejection.value = null), REJECTION_MS)
  shakeTimer = setTimeout(() => (shake.value = false), SHAKE_MS)
}

function showNotice(message: string) {
  notice.value = message
  clearTimeout(noticeTimer)
  noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
}

function takeHint() {
  hint.mutate(undefined, {
    onError: (error) => {
      const code = errorCode(error)
      if (code === 'nothing_to_hint') showNotice(t('word.hint.nothingLeft'))
      else if (!reloadsGame(error)) reject(t('word.errors.generic'))
    },
  })
}

function confirmGiveUp() {
  giveUp.mutate(undefined, {
    onError: (error) => {
      if (!reloadsGame(error)) reject(t('word.errors.generic'))
    },
  })
}

function startNewWord() {
  newWord.mutate(undefined, {
    onSuccess: () => {
      clearTimeout(resultTimer)
      resultVisible.value = false
      revealRow.value = null
      input.clear()
    },
    onError: (error) => {
      if (!reloadsGame(error)) reject(t('word.errors.generic'))
    },
  })
}

/** A new word mid-game drops the board, so the player is asked first once they've played. */
const {
  visible: newWordVisible,
  request: requestNewWord,
  confirm: confirmNewWord,
} = useConfirmedRestart(
  () => inProgress.value && (guesses.value.length > 0 || hints.value.length > 0),
  startNewWord,
)

function submit() {
  if (!input.isComplete.value) {
    reject(t('word.errors.tooShort'))
    return
  }
  revealRow.value = guesses.value.length
  guess.mutate(input.text.value, {
    onSuccess: () => input.clear(),
    onError: (error) => {
      const code = errorCode(error)
      if (reloadsGame(error)) return
      if (code === 'not_a_word' || code === 'invalid') reject(t(`word.errors.${code}`))
      else reject(t('word.errors.generic'))
    },
  })
}

onBeforeUnmount(() => {
  clearTimeout(rejectionTimer)
  clearTimeout(shakeTimer)
  clearTimeout(noticeTimer)
  clearTimeout(resultTimer)
})
</script>

<template>
  <GameShell :title="title">
    <template #actions>
      <GameActionButton
        v-if="practice && game"
        :label="t('word.practice.newWord')"
        icon="pi pi-refresh"
        :loading="newWord.isPending.value"
        :disabled="guess.isPending.value || hint.isPending.value || giveUp.isPending.value"
        data-test="new-word"
        @click="requestNewWord()"
      />
      <NewGameConfirm v-if="practice" v-model:visible="newWordVisible" @confirm="confirmNewWord" />
      <GameActionButton
        v-if="inProgress"
        :label="t('word.hint.label')"
        icon="pi pi-lightbulb"
        :loading="hint.isPending.value"
        :disabled="guess.isPending.value || giveUp.isPending.value"
        data-test="hint"
        @click="takeHint"
      />
      <GiveUpButton
        v-if="inProgress"
        v-model:visible="giveUpVisible"
        :loading="giveUp.isPending.value"
        :disabled="guess.isPending.value || hint.isPending.value"
        @confirm="confirmGiveUp"
      />
      <HowToPlay
        v-model:visible="rulesVisible"
        game="word"
        :sections="rulesSections"
        :auto-open="inProgress"
      />
    </template>
    <AppSpinner v-if="query.isPending.value" :aria-label="t('word.loading')" />
    <AppMessage v-else-if="noPuzzle" severity="info" data-test="no-puzzle">
      {{ t('word.noPuzzle') }}
    </AppMessage>
    <LockedPage
      v-else-if="lockedVariant"
      :variant="lockedVariant"
      :message="practice ? t(`common.practice.locked.${lockedVariant}`) : undefined"
    />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('word.errors.generic')"
      retryable
      @retry="query.refetch()"
    />
    <template v-else-if="game">
      <div class="word-game__message" aria-live="polite">
        <AppMessage v-if="rejection" severity="error" size="small" data-test="rejection">
          {{ rejection }}
        </AppMessage>
        <AppMessage v-else-if="notice" severity="info" size="small" data-test="hint-notice">
          {{ notice }}
        </AppMessage>
      </div>
      <WordBoard
        :guesses="guesses"
        :current="input.letters.value"
        :rows="game.max_attempts"
        :length="game.word_length"
        :reveal-row="revealRow"
        :shake="shake"
      />
      <div
        v-if="hints.length"
        class="word-game__hint-letters"
        :aria-label="t('word.hint.revealed', { letters: hints.join(', ') })"
        data-test="hint-letters"
      >
        <WordTile
          v-for="(letter, index) in hints"
          :key="index"
          class="word-game__hint-tile"
          :letter="letter"
          color="present"
          aria-hidden="true"
        />
      </div>
      <WordKeyboard
        v-if="inProgress"
        :colors="keyColors"
        :disabled="busy"
        @letter="input.addLetter"
        @enter="input.submit"
        @backspace="input.removeLetter"
      />
      <template v-if="finished">
        <AppButton
          v-if="!resultVisible"
          class="word-game__see-result"
          :label="t('word.result.see')"
          icon="pi pi-trophy"
          rounded
          raised
          data-test="see-result"
          @click="resultVisible = true"
        />
        <AppButton
          v-if="practice"
          class="word-game__see-result"
          :label="t('word.practice.playAgain')"
          icon="pi pi-refresh"
          rounded
          severity="secondary"
          :loading="newWord.isPending.value"
          data-test="play-again"
          @click="startNewWord"
        />
        <WordResult
          v-model:visible="resultVisible"
          :game="game"
          :practice="practice"
          @play-again="startNewWord"
        />
      </template>
    </template>
  </GameShell>
</template>

<style scoped>
/* Space kept for the message, so the board doesn't move when one appears. */
.word-game__message {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 1.75rem;
  margin-block: -0.5rem;
}

.word-game__hint-letters {
  display: flex;
  gap: 0.35rem;
}

.word-game__hint-tile {
  width: 2rem;
  font-size: 1rem;
}

.word-game__see-result {
  padding-inline: 1.5rem;
  font-weight: 600;
}
</style>
