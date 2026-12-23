// The daily games: their keys, icons and the rules shown on their landing page and in game.

export const GAME_KEYS = ['word', 'logic', 'math', 'trivia', 'geo', 'groups'] as const

export type GameKey = (typeof GAME_KEYS)[number]

export function isGameKey(value: unknown): value is GameKey {
  return typeof value === 'string' && (GAME_KEYS as readonly string[]).includes(value)
}

/** A PrimeIcons class for each game, used on its sticker (card, landing page, game). */
export const GAME_ICONS: Record<GameKey, string> = {
  word: 'pi pi-th-large',
  logic: 'pi pi-sun',
  math: 'pi pi-bullseye',
  trivia: 'pi pi-question',
  geo: 'pi pi-map-marker',
  groups: 'pi pi-objects-column',
}

/**
 * The games with a practice mode: those whose puzzles a program can make (a generator, or a bank
 * far larger than the dailies need). Trivia's questions and Grupuri's boards are written by hand,
 * so they have none; their landing pages have no Practice button.
 */
export const PRACTICE_GAMES: readonly GameKey[] = ['word', 'logic', 'math', 'geo']

export function hasPractice(game: GameKey): boolean {
  return PRACTICE_GAMES.includes(game)
}

/**
 * The class that gives an element one game's colors (`--dz-game`, `--dz-game-shadow`,
 * `--dz-game-strong`, `--dz-game-page`, `--dz-game-dot`), defined in app/styles/theme.css.
 */
export function gameThemeClass(game: GameKey): string {
  return `dz-game--${game}`
}

/** One rule: an icon and the key of its text under `rules.<game>`, with numbers to fill in. */
export interface RuleSpec {
  icon: string
  key: string
  params?: Record<string, number>
}

/** A group of rules under a heading from `common.howToPlay` (`rulesHeading`, ...). */
export interface RuleSectionSpec {
  heading: 'rules' | 'controls' | 'scoring'
  rules: RuleSpec[]
}

// The numbers are the backend's (each game's `rules.py`); keep them in step when they change.
export const GAME_RULES: Record<GameKey, RuleSectionSpec[]> = {
  word: [
    {
      heading: 'rules',
      rules: [
        { icon: 'pi pi-pencil', key: 'guess' },
        { icon: 'pi pi-palette', key: 'colors' },
      ],
    },
    {
      heading: 'scoring',
      rules: [
        { icon: 'pi pi-star', key: 'score' },
        { icon: 'pi pi-lightbulb', key: 'hint', params: { points: 2 } },
      ],
    },
  ],
  logic: [
    {
      heading: 'rules',
      rules: [
        { icon: 'pi pi-sun', key: 'oneSun' },
        { icon: 'pi pi-th-large', key: 'regions' },
        { icon: 'pi pi-ban', key: 'noTouching' },
      ],
    },
    {
      heading: 'controls',
      rules: [
        { icon: 'pi pi-times', key: 'mark' },
        { icon: 'pi pi-sun', key: 'sun' },
      ],
    },
    {
      heading: 'scoring',
      rules: [
        { icon: 'pi pi-stopwatch', key: 'score', params: { max: 1000, mistake: 50 } },
        { icon: 'pi pi-lightbulb', key: 'hint', params: { points: 100 } },
      ],
    },
  ],
  math: [
    {
      heading: 'rules',
      rules: [
        { icon: 'pi pi-bullseye', key: 'target' },
        { icon: 'pi pi-calculator', key: 'operations' },
        { icon: 'pi pi-undo', key: 'undo' },
      ],
    },
    {
      heading: 'scoring',
      rules: [
        { icon: 'pi pi-star', key: 'score', params: { exact: 1000, near: 900, step: 20 } },
        { icon: 'pi pi-lightbulb', key: 'hint', params: { points: 100 } },
      ],
    },
  ],
  trivia: [
    {
      heading: 'rules',
      rules: [
        { icon: 'pi pi-list', key: 'questions', params: { questions: 5, choices: 4 } },
        { icon: 'pi pi-check-circle', key: 'answer' },
      ],
    },
    {
      heading: 'scoring',
      rules: [
        { icon: 'pi pi-star', key: 'score', params: { questions: 5 } },
        { icon: 'pi pi-lightbulb', key: 'hint' },
      ],
    },
  ],
  geo: [
    {
      heading: 'rules',
      rules: [
        { icon: 'pi pi-image', key: 'rounds', params: { rounds: 5 } },
        { icon: 'pi pi-map-marker', key: 'pin' },
      ],
    },
    {
      heading: 'scoring',
      rules: [
        { icon: 'pi pi-star', key: 'score', params: { round: 1000, max: 5000, metres: 25 } },
        { icon: 'pi pi-lightbulb', key: 'hint', params: { points: 300 } },
      ],
    },
  ],
  groups: [
    {
      heading: 'rules',
      rules: [
        { icon: 'pi pi-objects-column', key: 'groups', params: { words: 16, groups: 4, size: 4 } },
        { icon: 'pi pi-check-square', key: 'select', params: { size: 4 } },
        { icon: 'pi pi-times-circle', key: 'mistakes', params: { mistakes: 4 } },
      ],
    },
    {
      heading: 'scoring',
      rules: [{ icon: 'pi pi-star', key: 'score', params: { group: 25, mistake: 5, max: 100 } }],
    },
  ],
}
