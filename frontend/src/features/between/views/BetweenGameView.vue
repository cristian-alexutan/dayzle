<!-- BetweenGameView: the daily game, or a subscriber's practice, inside the shared game frame. -->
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
import { useGameDateLabel } from '@/shared/composables/useGameDateLabel'
import { useGameDay } from '@/shared/composables/useGameDay'
import { lockedVariantFor } from '@/shared/utils/lockedVariant'

import {
  errorCode,
  useBetweenGameQuery,
  useBetweenHeartbeat,
  useGiveUpMutation,
  useGuessMutation,
  useHintMutation,
  useNewPracticeMutation,
  usePracticeGiveUpMutation,
  usePracticeGuessMutation,
  usePracticeHintMutation,
  usePracticeQuery,
} from '../api/queries'
import BetweenBoard from '../components/BetweenBoard.vue'
import BetweenResult from '../components/BetweenResult.vue'
import GuessForm from '../components/GuessForm.vue'
import type { BetweenBoardGame } from '../types'

const props = defineProps<{ practice?: boolean }>()

const DAY = useGameDay()
const MESSAGE_MS = 4000
const SHAKE_MS = 400

const { t } = useI18n()

const query = props.practice ? usePracticeQuery() : useBetweenGameQuery(DAY)
const guess = props.practice ? usePracticeGuessMutation() : useGuessMutation(DAY)
const hint = props.practice ? usePracticeHintMutation() : useHintMutation(DAY)
const giveUp = props.practice ? usePracticeGiveUpMutation() : useGiveUpMutation(DAY)
const newSecret = useNewPracticeMutation()

const game = computed<BetweenBoardGame | undefined>(() => query.data.value)
const inProgress = computed(() => game.value?.status === 'in_progress')
const finished = computed(() => game.value?.status === 'completed')
/** The two words the secret is known to be between, for the message of a word outside them. */
const range = computed(() => {
  const words = { start: game.value?.start ?? '', end: game.value?.end ?? '' }
  // Each guess is inside the range left by the one before, so the last on a side is the closest.
  for (const { word, position } of game.value?.guesses ?? []) {
    if (position === 'before') words.start = word
    else if (position === 'after') words.end = word
  }
  return words
})

const lockedVariant = computed(() => lockedVariantFor(errorCode(query.error.value)))
const noPuzzle = computed(() => errorCode(query.error.value) === 'no_puzzle')
const title = computed(() => t(props.practice ? 'between.practice.title' : 'between.title'))
const subtitle = useGameDateLabel(() => props.practice)

const rulesVisible = ref(false)
const giveUpVisible = ref(false)

/** A request is on its way, so the board takes no other action until it comes back. */
const busy = computed(
  () =>
    guess.isPending.value ||
    hint.isPending.value ||
    giveUp.isPending.value ||
    newSecret.isPending.value,
)

// The clock doesn't run while the rules or the give-up question are open.
useBetweenHeartbeat(
  DAY,
  () => !props.practice && inProgress.value && !rulesVisible.value && !giveUpVisible.value,
)

const text = ref('')
const message = ref<{ text: string; severity: 'error' | 'info' } | null>(null)
const shake = ref(false)
let messageTimer: ReturnType<typeof setTimeout> | undefined
let shakeTimer: ReturnType<typeof setTimeout> | undefined

function showMessage(content: string, severity: 'error' | 'info') {
  message.value = { text: content, severity }
  clearTimeout(messageTimer)
  messageTimer = setTimeout(() => (message.value = null), MESSAGE_MS)
}

function reject(content: string) {
  showMessage(content, 'error')
  shake.value = true
  clearTimeout(shakeTimer)
  shakeTimer = setTimeout(() => (shake.value = false), SHAKE_MS)
}

// The result opens by itself, both for a game just finished and for one finished earlier.
const resultVisible = ref(false)
watch(finished, (isFinished) => (resultVisible.value = isFinished), { immediate: true })

/** The game changed on the server (finished in another tab, or the subscription ended), so
 * reload it instead of showing an error. */
function reloadsGame(error: unknown) {
  const code = errorCode(error)
  if (code !== 'already_played' && !lockedVariantFor(code)) return false
  query.refetch()
  return true
}

function onFailure(error: unknown) {
  if (!reloadsGame(error)) reject(t('between.errors.generic'))
}

function sendGuess() {
  guess.mutate(text.value.trim(), {
    onSuccess: () => {
      text.value = ''
      message.value = null
    },
    onError: (error) => {
      const code = errorCode(error)
      if (code === 'out_of_range') reject(t('between.errors.out_of_range', range.value))
      else if (code === 'not_a_word' || code === 'invalid') reject(t(`between.errors.${code}`))
      else onFailure(error)
    },
  })
}

function takeHint() {
  hint.mutate(undefined, {
    onError: (error) => {
      if (errorCode(error) === 'nothing_to_hint') {
        showMessage(t('between.hint.nothingLeft'), 'info')
      } else onFailure(error)
    },
  })
}

function startNewSecret() {
  newSecret.mutate(undefined, {
    onSuccess: () => {
      text.value = ''
      message.value = null
    },
    onError: onFailure,
  })
}

/** A new secret mid-game drops the board, so the player is asked first once they've played. */
const {
  visible: newSecretVisible,
  request: requestNewSecret,
  confirm: confirmNewSecret,
} = useConfirmedRestart(
  () => inProgress.value && Boolean(game.value?.guesses.length || game.value?.hints_used),
  startNewSecret,
)

onBeforeUnmount(() => {
  clearTimeout(messageTimer)
  clearTimeout(shakeTimer)
})
</script>

<template>
  <GameShell :title="title" game="between" :subtitle="subtitle">
    <template #actions>
      <GameActionButton
        v-if="practice && game"
        :label="t('between.practice.newWord')"
        icon="pi pi-refresh"
        :loading="newSecret.isPending.value"
        :disabled="busy"
        data-test="new-word"
        @click="requestNewSecret()"
      />
      <NewGameConfirm
        v-if="practice"
        v-model:visible="newSecretVisible"
        @confirm="confirmNewSecret"
      />
      <GameActionButton
        v-if="inProgress"
        :label="t('between.hint.label')"
        icon="pi pi-lightbulb"
        :loading="hint.isPending.value"
        :disabled="busy"
        data-test="hint"
        @click="takeHint"
      />
      <GiveUpButton
        v-if="inProgress"
        v-model:visible="giveUpVisible"
        :loading="giveUp.isPending.value"
        :disabled="busy"
        @confirm="giveUp.mutate(undefined, { onError: onFailure })"
      />
      <HowToPlay v-model:visible="rulesVisible" game="between" />
    </template>
    <AppSpinner v-if="query.isPending.value" :aria-label="t('between.loading')" />
    <AppMessage v-else-if="noPuzzle" severity="info" data-test="no-puzzle">
      {{ t('between.noPuzzle') }}
    </AppMessage>
    <LockedPage
      v-else-if="lockedVariant"
      :variant="lockedVariant"
      :message="practice ? t(`common.practice.locked.${lockedVariant}`) : undefined"
    />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('between.errors.generic')"
      retryable
      @retry="query.refetch()"
    />
    <template v-else-if="game">
      <p v-if="inProgress" class="between-game__attempts" data-test="attempts">
        {{ t('between.attempt', { count: game.guesses.length + 1, max: game.max_attempts }) }}
      </p>
      <BetweenBoard :game="game">
        <template v-if="inProgress">
          <p v-if="game.known_prefix" class="between-game__known" data-test="known-prefix">
            {{ t('between.hint.startsWith') }} <strong>{{ game.known_prefix }}…</strong>
          </p>
          <GuessForm v-model="text" :busy="busy" :shake="shake" @guess="sendGuess" />
          <div class="between-game__message" aria-live="polite">
            <AppMessage
              v-if="message"
              :severity="message.severity"
              size="small"
              data-test="message"
            >
              {{ message.text }}
            </AppMessage>
          </div>
        </template>
        <p
          v-else
          class="between-game__answer"
          :class="{ 'between-game__answer--solved': game.solved }"
          data-test="board-answer"
        >
          {{ game.answer }}
        </p>
      </BetweenBoard>
      <template v-if="finished">
        <AppButton
          v-if="!resultVisible"
          class="between-game__see-result"
          :label="t('between.result.see')"
          icon="pi pi-trophy"
          data-test="see-result"
          @click="resultVisible = true"
        />
        <AppButton
          v-if="practice"
          class="between-game__see-result"
          :label="t('between.practice.playAgain')"
          icon="pi pi-refresh"
          severity="secondary"
          :loading="newSecret.isPending.value"
          data-test="play-again"
          @click="startNewSecret"
        />
        <BetweenResult
          v-model:visible="resultVisible"
          :game="game"
          :practice="practice"
          @play-again="startNewSecret"
        />
      </template>
    </template>
  </GameShell>
</template>

<style scoped>
.between-game__attempts {
  margin: 0;
  color: var(--dz-text-muted);
  font-weight: 600;
}

.between-game__known {
  margin: 0 0 0.5rem;
  color: var(--dz-text-muted);
}

.between-game__known strong {
  color: var(--dz-game-strong);
  font-size: 1.25rem;
}

/* Space kept for the message, so the board doesn't move when one appears. */
.between-game__message {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 2rem;
  margin-top: 0.25rem;
}

.between-game__answer {
  margin: 0;
  padding: 0.6rem 1rem;
  border-radius: 16px;
  background: var(--dz-accent);
  box-shadow: 0 4px 0 var(--dz-accent-shadow);
  color: var(--dz-on-accent);
  overflow-wrap: anywhere;
  font-size: 1.5rem;
  font-weight: 700;
  text-align: center;
}

.between-game__answer--solved {
  background: var(--dz-correct);
  box-shadow: 0 4px 0 var(--dz-correct-shadow);
  color: var(--dz-on-correct);
}

.between-game__see-result {
  padding-inline: 1.5rem;
  font-weight: 600;
}
</style>
