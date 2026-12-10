<!-- TriviaGameView: the daily 5-question quiz, or a subscriber's practice, inside the shared game frame. -->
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

import {
  errorCode,
  useAnswerMutation,
  useGiveUpMutation,
  useHintMutation,
  useNewPracticeMutation,
  usePracticeGiveUpMutation,
  usePracticeAnswerMutation,
  usePracticeHintMutation,
  usePracticeQuery,
  useTriviaGameQuery,
  useTriviaHeartbeat,
} from '../api/queries'
import QuestionCard from '../components/QuestionCard.vue'
import TriviaProgress from '../components/TriviaProgress.vue'
import TriviaResult from '../components/TriviaResult.vue'
import { useQuizProgress } from '../composables/useQuizProgress'
import type { TriviaBoardGame } from '../types'

const props = defineProps<{ practice?: boolean }>()

const DAY = useGameDay()
const NOTICE_MS = 3000
/**
 * Errors after which the server knows better than this page: reload the quiz from it. `invalid`
 * and `no_puzzle` come back when the day changed while the quiz was open (an answer sent just
 * after midnight): the reload then shows the new day's quiz, or that there is none.
 * `authentication_required` and `insufficient_tier`: the subscription ended during practice, so
 * the reload says so.
 */
const RESYNC_CODES = new Set([
  'already_played',
  'already_answered',
  'out_of_order',
  'invalid',
  'no_puzzle',
  'authentication_required',
  'insufficient_tier',
])
/** Where HowToPlay remembers, for `game="trivia"`, that the rules were seen. */
const RULES_SEEN_KEY = 'dayzle.trivia.rulesSeen'

const { t } = useI18n()

function rulesSeen(): boolean {
  try {
    return localStorage.getItem(RULES_SEEN_KEY) === 'yes'
  } catch {
    return true
  }
}

// The first time, HowToPlay opens the rules before the daily quiz is loaded: loading it starts
// the clock, so reading them doesn't count as play time. Practice has no clock, so it loads right
// away. HowToPlay remembers that they were seen, under the same key.
const started = ref(rulesSeen())
const rulesVisible = ref(false)

watch(rulesVisible, (visible, wasVisible) => {
  if (wasVisible && !visible) started.value = true
})

const query = props.practice ? usePracticeQuery() : useTriviaGameQuery(DAY, started)
const answer = props.practice ? usePracticeAnswerMutation() : useAnswerMutation(DAY)
const hint = props.practice ? usePracticeHintMutation() : useHintMutation(DAY)
const giveUp = props.practice ? usePracticeGiveUpMutation() : useGiveUpMutation(DAY)
const newQuiz = useNewPracticeMutation()

const game = computed<TriviaBoardGame | undefined>(() => query.data.value)
const inProgress = computed(() => game.value?.status === 'in_progress')
const lockedVariant = computed(() => lockedVariantFor(errorCode(query.error.value)))
const noPuzzle = computed(() => errorCode(query.error.value) === 'no_puzzle')
const title = computed(() => (props.practice ? t('trivia.practice.title') : t('trivia.title')))

const rulesSections = computed(() => [
  {
    heading: t('common.howToPlay.rulesHeading'),
    rules: [
      { icon: 'pi pi-list', text: t('trivia.rules.questions') },
      { icon: 'pi pi-check-circle', text: t('trivia.rules.answer') },
      { icon: 'pi pi-lock', text: t('trivia.rules.final') },
    ],
  },
  {
    heading: t('common.howToPlay.scoringHeading'),
    rules: [
      { icon: 'pi pi-star', text: t('trivia.rules.points') },
      { icon: 'pi pi-lightbulb', text: t('trivia.rules.hint') },
      { icon: 'pi pi-calendar', text: t('trivia.rules.once') },
      { icon: 'pi pi-stopwatch', text: t('trivia.rules.time') },
    ],
  },
])

const progress = useQuizProgress(game)
const { currentQuestion, currentAnswer, finished } = progress

/** The hint is for the question waiting for an answer. */
const canHint = computed(() => inProgress.value && !!currentQuestion.value && !currentAnswer.value)

/** A request is on its way, so the quiz takes no other action until it comes back. */
const busy = computed(
  () =>
    answer.isPending.value ||
    hint.isPending.value ||
    giveUp.isPending.value ||
    newQuiz.isPending.value,
)

const giveUpVisible = ref(false)

// The clock doesn't run while the rules or the give-up question are open.
useTriviaHeartbeat(
  DAY,
  () => !props.practice && inProgress.value && !rulesVisible.value && !giveUpVisible.value,
)

/** The choice being sent, highlighted until the server answers. */
const selected = ref<number | null>(null)
const answerError = ref<string | null>(null)

const correctText = computed(() => {
  const given = currentAnswer.value
  return currentQuestion.value?.choices.find((choice) => choice.id === given?.correct_choice)?.text
})

/** A friendly message, such as when the question already had its hint. */
const notice = ref<string | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined

function takeHint() {
  answerError.value = null
  hint.mutate(undefined, {
    onError: (error) => {
      const code = errorCode(error)
      if (code === 'nothing_to_hint') {
        notice.value = t('trivia.hint.nothingLeft')
        clearTimeout(noticeTimer)
        noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
      } else if (code !== null && RESYNC_CODES.has(code)) query.refetch()
      else answerError.value = t('trivia.errors.generic')
    },
  })
}

onBeforeUnmount(() => clearTimeout(noticeTimer))

function confirmGiveUp() {
  answerError.value = null
  giveUp.mutate(undefined, {
    // Go straight to the result, even from the feedback of a question just answered.
    onSuccess: () => progress.next(),
    onError: (error) => {
      const code = errorCode(error)
      if (code !== null && RESYNC_CODES.has(code)) query.refetch()
      else answerError.value = t('trivia.errors.generic')
    },
  })
}

function startNewQuiz() {
  answerError.value = null
  newQuiz.mutate(undefined, {
    onSuccess: () => progress.next(),
    onError: (error) => {
      const code = errorCode(error)
      if (code === 'no_puzzle') answerError.value = t('trivia.practice.tooFew')
      else if (code !== null && RESYNC_CODES.has(code)) query.refetch()
      else answerError.value = t('trivia.errors.generic')
    },
  })
}

function choose(choiceId: number) {
  const question = currentQuestion.value
  if (!question || currentAnswer.value || busy.value) return
  selected.value = choiceId
  answerError.value = null
  answer.mutate(
    { question: question.id, choice: choiceId },
    {
      onSuccess: () => progress.review(question.id),
      onError: (error) => {
        const code = errorCode(error)
        if (code !== null && RESYNC_CODES.has(code)) query.refetch()
        else answerError.value = t('trivia.errors.answer')
      },
      onSettled: () => (selected.value = null),
    },
  )
}
/** A new game mid-game drops the board, so the player is asked first once they've played. */
const {
  visible: newGameVisible,
  request: requestNewGame,
  confirm: confirmNewGame,
} = useConfirmedRestart(
  () =>
    inProgress.value &&
    ((game.value?.answers.length ?? 0) > 0 || (game.value?.hints.length ?? 0) > 0),
  startNewQuiz,
)
</script>

<template>
  <GameShell :title="title" data-test="trivia-game">
    <template #actions>
      <GameActionButton
        v-if="practice && game"
        :label="t('trivia.practice.newQuiz')"
        icon="pi pi-sync"
        :loading="newQuiz.isPending.value"
        :disabled="answer.isPending.value || hint.isPending.value || giveUp.isPending.value"
        data-test="new-quiz"
        @click="requestNewGame()"
      />
      <NewGameConfirm v-if="practice" v-model:visible="newGameVisible" @confirm="confirmNewGame" />
      <GameActionButton
        v-if="canHint"
        :label="t('trivia.hint.label')"
        icon="pi pi-lightbulb"
        :loading="hint.isPending.value"
        :disabled="answer.isPending.value || giveUp.isPending.value"
        data-test="hint"
        @click="takeHint"
      />
      <GiveUpButton
        v-if="inProgress"
        v-model:visible="giveUpVisible"
        :loading="giveUp.isPending.value"
        :disabled="answer.isPending.value || hint.isPending.value"
        @confirm="confirmGiveUp"
      />
      <HowToPlay
        v-model:visible="rulesVisible"
        game="trivia"
        :sections="rulesSections"
        :auto-open="!started || inProgress"
      />
    </template>
    <AppSpinner
      v-if="query.isPending.value"
      :aria-label="t('trivia.loading')"
      data-test="loading"
    />
    <AppMessage v-else-if="noPuzzle" severity="info" data-test="no-puzzle">
      {{ t(practice ? 'trivia.practice.tooFew' : 'trivia.noPuzzle') }}
    </AppMessage>
    <LockedPage
      v-else-if="lockedVariant"
      :variant="lockedVariant"
      :message="practice ? t(`common.practice.locked.${lockedVariant}`) : undefined"
    />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('trivia.errors.generic')"
      retryable
      data-test="load-error"
      @retry="query.refetch()"
    />
    <template v-else-if="game">
      <TriviaResult
        v-if="finished"
        :game="game"
        :practice="practice"
        :starting="newQuiz.isPending.value"
        @play-again="startNewQuiz"
      />
      <template v-else-if="currentQuestion">
        <TriviaProgress
          :current="progress.currentIndex.value + 1"
          :total="game.questions.length"
          :outcomes="progress.outcomes.value"
        />
        <QuestionCard
          :question="currentQuestion"
          :choice-state="progress.choiceState"
          :selected="selected"
          :disabled="!!currentAnswer || busy"
          @choose="choose"
        />
        <div class="trivia-game__feedback" aria-live="polite">
          <AppMessage v-if="answerError" severity="error" size="small" data-test="answer-error">
            {{ answerError }}
          </AppMessage>
          <AppMessage v-else-if="notice" severity="info" size="small" data-test="hint-notice">
            {{ notice }}
          </AppMessage>
          <p
            v-else-if="currentAnswer"
            class="trivia-game__verdict"
            :class="
              currentAnswer.is_correct
                ? 'trivia-game__verdict--right'
                : 'trivia-game__verdict--wrong'
            "
            data-test="feedback"
          >
            <template v-if="currentAnswer.is_correct">{{ t('trivia.feedback.right') }}</template>
            <template v-else>{{ t('trivia.feedback.wrong', { answer: correctText }) }}</template>
          </p>
        </div>
        <AppButton
          v-if="currentAnswer"
          :label="progress.isLast.value ? t('trivia.seeResult') : t('trivia.next')"
          :icon="progress.isLast.value ? 'pi pi-trophy' : 'pi pi-arrow-right'"
          icon-pos="right"
          rounded
          data-test="next"
          @click="progress.next()"
        />
      </template>
    </template>
  </GameShell>
</template>

<style scoped>
/* Space kept for the feedback, so the button doesn't jump when it appears. */
.trivia-game__feedback {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 1.75rem;
}

.trivia-game__verdict {
  margin: 0;
  font-weight: 700;
  text-align: center;
}

.trivia-game__verdict--right {
  color: var(--dz-primary-strong);
}

.trivia-game__verdict--wrong {
  color: var(--dz-accent-strong);
}
</style>
