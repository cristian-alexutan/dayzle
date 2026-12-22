<!-- GeoGameView: the daily GeoGuesser game, or a subscriber's practice in a region they choose,
     inside the shared game frame. -->
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import AppButton from '@/shared/components/AppButton.vue'
import AppMessage from '@/shared/components/AppMessage.vue'
import AppSelect from '@/shared/components/AppSelect.vue'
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
  errorDetails,
  useGeoGameQuery,
  useGeoHeartbeat,
  useGiveUpMutation,
  useGuessMutation,
  useHintMutation,
  useNewPracticeMutation,
  usePracticeGiveUpMutation,
  usePracticeGuessMutation,
  usePracticeHintMutation,
  usePracticeQuery,
  useRegionsQuery,
} from '../api/queries'
import GeoMap from '../components/GeoMap.vue'
import ConfettiBurst from '../components/ConfettiBurst.vue'
import GeoResult from '../components/GeoResult.vue'
import StreetViewPanorama from '../components/StreetViewPanorama.vue'
import { useDistanceFormat } from '../composables/useDistanceFormat'
import { usePinPlacement } from '../composables/usePinPlacement'
import type { GeoBoardGame, RegionKey, RoundResult } from '../types'

const props = defineProps<{ practice?: boolean }>()

const DAY = useGameDay()
/** Errors that mean the saved game moved on (another tab, a double click): reload it. */
const STALE_CODES = new Set([
  'already_answered',
  'already_played',
  'region_locked',
  'invalid',
  'authentication_required',
  'insufficient_tier',
])
/** A guess closer than this to the real spot is celebrated with confetti. */
const CONFETTI_UNDER_M = 100

const { t } = useI18n()
const formatDistance = useDistanceFormat()

/** The region played: the backend's default one, unless the player continues in another. */
const region = ref<RegionKey>(undefined)

const query = props.practice ? usePracticeQuery() : useGeoGameQuery(DAY, region)
const guess = props.practice ? usePracticeGuessMutation() : useGuessMutation(DAY, region)
const hintMutation = props.practice ? usePracticeHintMutation() : useHintMutation(DAY, region)
const giveUp = props.practice ? usePracticeGiveUpMutation() : useGiveUpMutation(DAY, region)
const newGame = useNewPracticeMutation()

const game = computed<GeoBoardGame | undefined>(() => query.data.value)
const inProgress = computed(() => game.value?.status === 'in_progress')

const code = computed(() => errorCode(query.error.value))
const lockedVariant = computed(() => lockedVariantFor(errorCode(query.error.value)))
const noPuzzle = computed(() => code.value === 'no_puzzle')
/** The region doesn't exist or is switched off: a setup problem, not a day without a game. */
const noRegion = computed(() => code.value === 'no_region')

/** The key of the region today's game was started in, when it isn't the one opened. */
const lockedKey = computed(() => {
  if (code.value !== 'region_locked') return null
  const key = errorDetails(query.error.value)?.region
  return typeof key === 'string' && key ? key : null
})
const regions = useRegionsQuery(() => props.practice || lockedKey.value !== null)
/** Its name for the player, or the key until the regions have loaded. */
const lockedName = computed(
  () => regions.data.value?.find((item) => item.key === lockedKey.value)?.name ?? lockedKey.value,
)

/** Finish today's game where it was started: the backend accepts that region. */
function continueInLockedRegion() {
  region.value = lockedKey.value ?? undefined
}

const giveUpVisible = ref(false)

// The clock doesn't run while the rules ("?") or the give-up question are open, and never in practice.
const rulesVisible = ref(false)
useGeoHeartbeat(
  DAY,
  () => !props.practice && inProgress.value && !rulesVisible.value && !giveUpVisible.value,
)

const { pin, outside, place, clear } = usePinPlacement({
  bounds: () => game.value?.region.bounds,
  round: () => game.value?.current_round,
})

/**
 * The round just guessed, shown on the reveal map until the player moves on. After the fifth
 * guess the game is already finished, and the end screen comes after this reveal.
 */
const revealed = ref<RoundResult | null>(null)
const phase = computed(() => {
  if (revealed.value) return 'reveal'
  return inProgress.value ? 'guess' : 'result'
})

/**
 * What the main window shows while guessing: the panorama, or the map to put the pin on. Both
 * stay mounted once opened, so switching keeps where the player looked and the pin.
 */
const view = ref<'panorama' | 'map'>('panorama')
/**
 * The map is made the first time it's opened, when its window has a size to fit the region, and
 * then kept for the rest of the game: it also shows each round's reveal.
 */
const mapOpened = ref(false)
/** The reveal is drawn on the guess map, so the main window shows the map then. */
const shown = computed(() => (phase.value === 'reveal' ? 'map' : view.value))
/** The round being revealed, kept in one array so the map only redraws when it changes. */
const mapResults = computed(() =>
  phase.value === 'reveal' && revealed.value ? [revealed.value] : [],
)

function openMap() {
  view.value = 'map'
  mapOpened.value = true
}

function backToPanorama() {
  view.value = 'panorama'
}

// Every round starts on its panorama.
watch(
  () => game.value?.current_round,
  () => {
    view.value = 'panorama'
  },
)

/** The current round's hint circle, once taken. */
const roundHint = computed(
  () => game.value?.hints.find((given) => given.round === game.value?.current_round) ?? null,
)

/** A friendly message, such as when the round already had its hint. */
const hintNotice = ref<string | null>(null)

/** Take the round's hint, then show the map with its circle. */
function takeHint() {
  guessError.value = null
  hintNotice.value = null
  hintMutation.mutate(undefined, {
    onSuccess: openMap,
    onError: (error) => {
      const errorCodeValue = errorCode(error)
      if (errorCodeValue === 'nothing_to_hint') {
        hintNotice.value = t('geo.hint.nothingLeft')
        openMap()
      } else if (errorCodeValue && STALE_CODES.has(errorCodeValue)) {
        guessError.value = t('geo.errors.stale')
        query.refetch()
      } else guessError.value = t('geo.errors.generic')
    },
  })
}

/** Shown when the server refuses a guess or can't be reached. */
const guessError = ref<string | null>(null)

function sendGuess() {
  const round = game.value?.current_round
  if (!pin.value || !round) return
  guessError.value = null
  guess.mutate(
    { round, ...pin.value },
    {
      onSuccess: (updated) => {
        revealed.value = updated.results.find((result) => result.round === round) ?? null
        clear()
      },
      onError: (error) => {
        const errorCodeValue = errorCode(error)
        if (errorCodeValue === 'invalid' && errorDetails(error)?.bounds === 'outside') {
          guessError.value = t('geo.errors.outside', { region: game.value?.region.name })
        } else if (errorCodeValue && STALE_CODES.has(errorCodeValue)) {
          guessError.value = t('geo.errors.stale')
          clear()
          query.refetch()
        } else {
          // Network or server trouble: keep the pin so the player can try again.
          guessError.value = t('geo.errors.generic')
        }
      },
    },
  )
}

function confirmGiveUp() {
  guessError.value = null
  hintNotice.value = null
  giveUp.mutate(undefined, {
    onSuccess: clear,
    onError: (error) => {
      const errorCodeValue = errorCode(error)
      if (errorCodeValue && STALE_CODES.has(errorCodeValue)) {
        guessError.value = t('geo.errors.stale')
        query.refetch()
      } else guessError.value = t('geo.errors.generic')
    },
  })
}

/** Why the last new practice game couldn't start, such as a region without enough places. */
const practiceError = ref<string | null>(null)

/**
 * Start a new practice game: in another region when the player picks one, else in the same.
 * A new region gets a new map, since a map stays framed on the region it was made for.
 */
function startPractice(regionKey?: string) {
  practiceError.value = null
  guessError.value = null
  hintNotice.value = null
  const changesRegion = regionKey !== undefined && regionKey !== game.value?.region.key
  newGame.mutate(regionKey, {
    onSuccess: () => {
      revealed.value = null
      view.value = 'panorama'
      if (changesRegion) mapOpened.value = false
      clear()
    },
    onError: (error) => {
      const errorCodeValue = errorCode(error)
      if (lockedVariantFor(errorCodeValue)) query.refetch()
      else if (errorCodeValue === 'no_puzzle') practiceError.value = t('geo.practice.tooFew')
      else practiceError.value = t('geo.errors.generic')
    },
  })
}

/** A new game or another region drops the game, so the player is asked first once they've played. */
const {
  visible: newGameVisible,
  request: requestNewGame,
  confirm: confirmNewGame,
} = useConfirmedRestart(
  () =>
    inProgress.value &&
    ((game.value?.results.length ?? 0) > 0 || (game.value?.hints.length ?? 0) > 0),
  startPractice,
)

const regionOptions = computed(() => regions.data.value ?? [])

function nextRound() {
  revealed.value = null
  guessError.value = null
  hintNotice.value = null
  view.value = 'panorama'
}

const hint = computed(() => {
  if (guessError.value) return guessError.value
  if (outside.value) return t('geo.errors.outside', { region: game.value?.region.name })
  return null
})

/** The title around its first "o", which is drawn as a globe: "Ge", "Guesser". */
const title = computed(() => t(props.practice ? 'geo.practice.title' : 'geo.title'))
const subtitle = useGameDateLabel(() => props.practice)
const titleParts = computed(() => {
  const at = title.value.indexOf('o')
  return at < 0 ? null : [title.value.slice(0, at), title.value.slice(at + 1)]
})
</script>

<template>
  <GameShell :title="title" wide game="geo" :subtitle="subtitle">
    <template #title>
      <span v-if="titleParts" class="geo-title" data-test="title">
        <span class="geo-title__label">{{ title }}</span>
        <span aria-hidden="true">
          {{ titleParts[0] }}<i class="pi pi-globe geo-title__globe" />{{ titleParts[1] }}
        </span>
      </span>
      <template v-else>{{ title }}</template>
    </template>
    <template #actions>
      <GameActionButton
        v-if="practice && game"
        :label="t('geo.practice.newGame')"
        icon="pi pi-sync"
        :loading="newGame.isPending.value"
        :disabled="guess.isPending.value || hintMutation.isPending.value || giveUp.isPending.value"
        data-test="new-game"
        @click="requestNewGame()"
      />
      <NewGameConfirm v-if="practice" v-model:visible="newGameVisible" @confirm="confirmNewGame" />
      <GameActionButton
        v-if="game && phase === 'guess'"
        :label="t('geo.hint.label')"
        icon="pi pi-lightbulb"
        :loading="hintMutation.isPending.value"
        :disabled="guess.isPending.value || giveUp.isPending.value"
        data-test="hint"
        @click="takeHint"
      />
      <GiveUpButton
        v-if="game && phase === 'guess'"
        v-model:visible="giveUpVisible"
        :loading="giveUp.isPending.value"
        :disabled="guess.isPending.value || hintMutation.isPending.value"
        @confirm="confirmGiveUp"
      />
      <HowToPlay v-model:visible="rulesVisible" game="geo" />
    </template>
    <AppSpinner v-if="query.isPending.value" :aria-label="t('geo.loading')" />
    <LockedPage
      v-else-if="lockedVariant"
      :variant="lockedVariant"
      :message="practice ? t(`common.practice.locked.${lockedVariant}`) : undefined"
    />
    <template v-else>
      <div v-if="practice" class="geo-game__practice" data-test="practice-bar">
        <label for="geo-practice-region">{{ t('geo.practice.region') }}</label>
        <AppSelect
          input-id="geo-practice-region"
          :model-value="game?.region.key"
          :options="regionOptions"
          option-label="name"
          option-value="key"
          :placeholder="t('geo.practice.chooseRegion')"
          :loading="regions.isPending.value"
          :disabled="
            newGame.isPending.value ||
            guess.isPending.value ||
            hintMutation.isPending.value ||
            giveUp.isPending.value
          "
          data-test="practice-region"
          @update:model-value="requestNewGame"
        />
      </div>
      <p v-if="practiceError" class="geo-game__error" role="alert" data-test="practice-error">
        <i class="pi pi-exclamation-circle" aria-hidden="true" />
        <span>{{ practiceError }}</span>
      </p>
      <AppMessage v-if="noPuzzle" severity="info" data-test="no-puzzle">
        {{ t(practice ? 'geo.practice.tooFew' : 'geo.noPuzzle') }}
      </AppMessage>
      <div v-else-if="lockedKey !== null" class="geo-game__locked" data-test="region-locked">
        <AppMessage severity="info">
          {{ t('geo.regionLocked', { region: lockedName }) }}
        </AppMessage>
        <AppButton
          :label="t('geo.continueIn', { region: lockedName })"
          icon="pi pi-arrow-right"
          icon-pos="right"
          data-test="continue-region"
          @click="continueInLockedRegion"
        />
      </div>
      <ErrorState
        v-else-if="query.isError.value"
        :message="t(noRegion ? 'geo.errors.noRegion' : 'geo.errors.generic')"
        :retryable="!noRegion"
        @retry="query.refetch()"
      />
      <template v-else-if="game">
        <template v-if="phase !== 'result'">
          <ConfettiBurst
            v-if="revealed && revealed.distance_m < CONFETTI_UNDER_M"
            :key="revealed.round"
          />
          <div class="geo-game__status">
            <span data-test="round">
              {{
                t('geo.round', {
                  round: revealed?.round ?? game.current_round,
                  rounds: game.rounds,
                })
              }}
            </span>
            <span data-test="score">
              {{ t('geo.score', { score: game.total_score, max: game.max_score }) }}
            </span>
          </div>
          <!--
            One panorama and one map serve the whole game (each new one is a billed Google load).
            Both layers keep their size while hidden, so Google never draws into a 0×0 box.
          -->
          <div class="geo-game__stage geo-frame--stage" :data-view="shown" data-test="stage">
            <StreetViewPanorama
              v-if="game.panorama_id"
              class="geo-game__layer"
              :class="{ 'geo-game__layer--hidden': shown !== 'panorama' }"
              :panorama-id="game.panorama_id"
            />
            <GeoMap
              v-if="mapOpened"
              :key="game.region.key"
              class="geo-game__layer"
              :class="{ 'geo-game__layer--hidden': shown !== 'map' }"
              :bounds="game.region.bounds"
              :pin="phase === 'guess' ? pin : null"
              :results="mapResults"
              :disabled="guess.isPending.value"
              :hint="phase === 'guess' ? roundHint : null"
              :aria-label="t(phase === 'reveal' ? 'geo.map.reveal' : 'geo.map.guess')"
              @place="place"
            />
          </div>

          <template v-if="phase === 'guess'">
            <p v-if="hint" class="geo-game__error" role="alert" data-test="guess-error">
              <i class="pi pi-exclamation-circle" aria-hidden="true" />
              <span>{{ hint }}</span>
            </p>
            <AppButton
              v-if="view === 'panorama'"
              class="geo-game__action"
              :label="t('geo.openMap')"
              icon="pi pi-map"
              data-test="open-map"
              @click="openMap"
            />
            <template v-else>
              <p v-if="!hint && hintNotice" class="geo-game__notice" data-test="hint-notice">
                {{ hintNotice }}
              </p>
              <p v-else-if="!hint" class="geo-game__help">
                {{ t(roundHint ? 'geo.hint.inCircle' : 'geo.placePin') }}
              </p>
              <div class="geo-game__actions">
                <AppButton
                  :label="t('geo.backToPanorama')"
                  icon="pi pi-image"
                  severity="secondary"
                  data-test="back-to-panorama"
                  @click="backToPanorama"
                />
                <AppButton
                  :label="t('geo.guess')"
                  icon="pi pi-map-marker"
                  :disabled="!pin || guess.isPending.value || giveUp.isPending.value"
                  :loading="guess.isPending.value"
                  data-test="guess"
                  @click="sendGuess"
                />
              </div>
            </template>
          </template>

          <template v-else-if="revealed">
            <p class="geo-game__reveal" data-test="reveal">
              <strong>{{ t('geo.points', { score: revealed.score }) }}</strong>
              <span>{{
                t('geo.distance', { distance: formatDistance(revealed.distance_m) })
              }}</span>
              <span v-if="revealed.hinted" data-test="reveal-hinted">
                <i class="pi pi-lightbulb" aria-hidden="true" />
                {{ t('geo.hint.used', { points: game.hint_penalty }) }}
              </span>
            </p>
            <AppButton
              class="geo-game__action"
              :label="t(inProgress ? 'geo.next' : 'geo.seeResult')"
              icon="pi pi-arrow-right"
              icon-pos="right"
              data-test="next"
              @click="nextRound"
            />
          </template>
        </template>

        <GeoResult
          v-else
          :game="game"
          :practice="practice"
          :starting="newGame.isPending.value"
          @play-again="startPractice()"
        />
      </template>
    </template>
  </GameShell>
</template>

<style scoped>
/* The visible title is drawn with a globe; this text is what screen readers read. */
.geo-title__label {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

.geo-title__globe {
  margin: 0 0.04em;
  color: var(--dz-game-strong);
  font-size: 0.78em;
  vertical-align: 0.04em;
}

.geo-game__practice {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  font-weight: 600;
}

.geo-game__practice :deep(.p-select) {
  flex: 1;
  max-width: 20rem;
}

.geo-game__locked {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
}

/* Round and score as white pills above the window. */
.geo-game__status {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
  width: 100%;
}

.geo-game__status > span {
  padding: 0.4rem 0.875rem;
  border-radius: var(--dz-radius-pill);
  background: var(--dz-surface);
  box-shadow: var(--dz-shadow-outline);
  font-size: 0.875rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

/* A hint notice, in RoGuesser's blue. */
.geo-game__notice {
  margin: 0;
  color: var(--dz-game-strong);
  font-weight: 600;
  text-align: center;
}

.geo-game__help {
  margin: 0;
  color: var(--dz-text-muted);
  font-size: 0.875rem;
}

.geo-game__error {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  width: 100%;
  margin: 0;
  color: var(--dz-accent-strong);
  font-size: 0.95rem;
  font-weight: 600;
}

.geo-game__reveal {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  margin: 0;
  font-size: 1.1rem;
}

.geo-game__reveal strong {
  color: var(--dz-game-strong);
  font-size: 1.75rem;
}

.geo-game__stage {
  position: relative;
  width: 100%;
  margin-bottom: 0.75rem;
}

.geo-game__layer {
  position: absolute;
  inset: 0;
  height: auto;
}

.geo-game__layer--hidden {
  visibility: hidden;
}

.geo-game__action {
  width: 100%;
  max-width: 24rem;
}

.geo-game__actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  width: 100%;
  max-width: 32rem;
}
</style>
