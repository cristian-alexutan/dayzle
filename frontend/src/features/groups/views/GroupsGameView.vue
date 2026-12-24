<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSpinner from '@/shared/components/AppSpinner.vue'
import ErrorState from '@/shared/components/ErrorState.vue'
import GameShell from '@/shared/components/GameShell.vue'
import GiveUpButton from '@/shared/components/GiveUpButton.vue'
import HowToPlay from '@/shared/components/HowToPlay.vue'
import LockedPage from '@/shared/components/LockedPage.vue'
import { useGameDateLabel } from '@/shared/composables/useGameDateLabel'
import { useGameDay } from '@/shared/composables/useGameDay'
import { lockedVariantFor } from '@/shared/utils/lockedVariant'

import {
  errorCode,
  useGiveUpMutation,
  useGroupsGameQuery,
  useGroupsHeartbeat,
  useGuessMutation,
} from '../api/queries'
import BoardWord from '../components/BoardWord.vue'
import GroupRow from '../components/GroupRow.vue'
import GroupsResult from '../components/GroupsResult.vue'
import type { GroupsGame } from '../types'

const DAY = useGameDay()
const GROUP_SIZE = 4
const NOTICE_MS = 3000
const RESYNC_CODES = new Set([
  'already_played',
  'invalid',
  'no_puzzle',
  'authentication_required',
  'insufficient_tier',
])

const { t } = useI18n()

const query = useGroupsGameQuery(DAY)
const guess = useGuessMutation(DAY)
const giveUp = useGiveUpMutation(DAY)

const game = computed<GroupsGame | undefined>(() => query.data.value)
const inProgress = computed(() => game.value?.status === 'in_progress')
const finished = computed(() => game.value?.status === 'completed')
const lockedVariant = computed(() => lockedVariantFor(errorCode(query.error.value)))
const noPuzzle = computed(() => errorCode(query.error.value) === 'no_puzzle')
const subtitle = useGameDateLabel()

const giveUpVisible = ref(false)
const rulesVisible = ref(false)
useGroupsHeartbeat(DAY, () => inProgress.value && !rulesVisible.value && !giveUpVisible.value)

const order = ref<string[]>([])
const selected = ref<string[]>([])
const error = ref<string | null>(null)
const notice = ref<string | null>(null)
let noticeTimer: ReturnType<typeof setTimeout> | undefined

const foundWords = computed(() => new Set(game.value?.found.flatMap((group) => group.words)))

watch(
  () => game.value?.words,
  (words) => {
    if (!words) return
    const kept = order.value.filter((word) => words.includes(word))
    order.value = kept.length === words.length ? kept : [...words]
  },
  { immediate: true },
)

const board = computed(() => order.value.filter((word) => !foundWords.value.has(word)))

const missed = computed(() => {
  const found = new Set(game.value?.found.map((group) => group.level))
  return (game.value?.solution ?? []).filter((group) => !found.has(group.level))
})

const mistakesLeft = computed(() =>
  game.value ? Math.max(0, game.value.max_mistakes - game.value.mistakes) : 0,
)

const busy = computed(() => guess.isPending.value || giveUp.isPending.value)

function showNotice(text: string) {
  notice.value = text
  clearTimeout(noticeTimer)
  noticeTimer = setTimeout(() => (notice.value = null), NOTICE_MS)
}

onBeforeUnmount(() => clearTimeout(noticeTimer))

function toggle(word: string) {
  if (busy.value || !inProgress.value) return
  if (selected.value.includes(word)) {
    selected.value = selected.value.filter((item) => item !== word)
  } else if (selected.value.length < GROUP_SIZE) {
    selected.value = [...selected.value, word]
  }
}

function shuffle() {
  const words = [...order.value]
  for (let i = words.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[words[i], words[j]] = [words[j]!, words[i]!]
  }
  order.value = words
}

function deselect() {
  selected.value = []
}

function handleError(err: unknown) {
  const code = errorCode(err)
  if (code === 'already_guessed') showNotice(t('groups.alreadyGuessed'))
  else if (code !== null && RESYNC_CODES.has(code)) query.refetch()
  else error.value = t('groups.errors.generic')
}

function submit() {
  if (selected.value.length !== GROUP_SIZE || busy.value) return
  error.value = null
  guess.mutate([...selected.value], {
    onSuccess: (updated) => {
      const last = updated.guesses[updated.guesses.length - 1]
      if (last?.correct) selected.value = []
      else if (last?.one_away && updated.status === 'in_progress') showNotice(t('groups.oneAway'))
    },
    onError: handleError,
  })
}

function confirmGiveUp() {
  error.value = null
  giveUp.mutate(undefined, { onError: handleError })
}
</script>

<template>
  <GameShell :title="t('groups.title')" game="groups" :subtitle="subtitle" data-test="groups-game">
    <template #actions>
      <GiveUpButton
        v-if="inProgress"
        v-model:visible="giveUpVisible"
        :loading="giveUp.isPending.value"
        :disabled="guess.isPending.value"
        @confirm="confirmGiveUp"
      />
      <HowToPlay v-model:visible="rulesVisible" game="groups" />
    </template>
    <AppSpinner
      v-if="query.isPending.value"
      :aria-label="t('groups.loading')"
      data-test="loading"
    />
    <AppMessage v-else-if="noPuzzle" severity="info" data-test="no-puzzle">
      {{ t('groups.noPuzzle') }}
    </AppMessage>
    <LockedPage v-else-if="lockedVariant" :variant="lockedVariant" />
    <ErrorState
      v-else-if="query.isError.value"
      :message="t('groups.errors.generic')"
      retryable
      data-test="load-error"
      @retry="query.refetch()"
    />
    <template v-else-if="game">
      <p v-if="inProgress" class="groups-game__prompt">{{ t('groups.prompt') }}</p>
      <ol class="groups-game__found" :aria-label="t('groups.foundLabel')">
        <GroupRow v-for="group in game.found" :key="group.level" :group="group" />
        <GroupRow v-for="group in missed" :key="group.level" :group="group" missed />
      </ol>
      <div
        v-if="inProgress"
        class="groups-game__board"
        role="group"
        :aria-label="t('groups.boardLabel')"
        data-test="board"
      >
        <BoardWord
          v-for="word in board"
          :key="word"
          :word="word"
          :selected="selected.includes(word)"
          :disabled="busy || (!selected.includes(word) && selected.length === 4)"
          @toggle="toggle(word)"
        />
      </div>
      <template v-if="inProgress">
        <p class="groups-game__mistakes" data-test="mistakes">
          <span>{{ t('groups.mistakesLeft', { count: mistakesLeft }, mistakesLeft) }}</span>
          <span class="groups-game__dots" aria-hidden="true">
            <span
              v-for="n in game.max_mistakes"
              :key="n"
              class="groups-game__dot"
              :class="{ 'groups-game__dot--used': n > mistakesLeft }"
            />
          </span>
        </p>
        <div class="groups-game__feedback" aria-live="polite">
          <AppMessage v-if="error" severity="error" size="small" data-test="guess-error">
            {{ error }}
          </AppMessage>
          <AppMessage v-else-if="notice" severity="info" size="small" data-test="notice">
            {{ notice }}
          </AppMessage>
        </div>
        <div class="groups-game__controls">
          <AppButton
            :label="t('groups.shuffle')"
            icon="pi pi-sync"
            severity="secondary"
            :disabled="busy"
            data-test="shuffle"
            @click="shuffle"
          />
          <AppButton
            :label="t('groups.deselect')"
            severity="secondary"
            :disabled="busy || selected.length === 0"
            data-test="deselect"
            @click="deselect"
          />
          <AppButton
            :label="t('groups.submit')"
            :loading="guess.isPending.value"
            :disabled="selected.length !== 4 || giveUp.isPending.value"
            data-test="submit"
            @click="submit"
          />
        </div>
      </template>
      <GroupsResult v-if="finished" :game="game" />
    </template>
  </GameShell>
</template>

<style scoped>
.groups-game__prompt {
  margin: 0;
  font-weight: 600;
  text-align: center;
}

.groups-game__found {
  display: flex;
  flex-direction: column;
  gap: 0.625rem;
  width: 100%;
  margin: 0;
  padding: 0;
}

.groups-game__found:empty {
  display: none;
}

.groups-game__board {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.5rem;
  width: 100%;
}

.groups-game__mistakes {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0;
  color: var(--dz-text-muted);
  font-weight: 600;
}

.groups-game__dots {
  display: inline-flex;
  gap: 0.375rem;
}

.groups-game__dot {
  width: 0.875rem;
  height: 0.875rem;
  border: 2px solid var(--dz-game-strong);
  border-radius: 50%;
  background: var(--dz-game-strong);
}

.groups-game__dot--used {
  background: transparent;
}

.groups-game__feedback {
  display: flex;
  justify-content: center;
  width: 100%;
  min-height: 1.75rem;
}

.groups-game__controls {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.5rem;
}
</style>
