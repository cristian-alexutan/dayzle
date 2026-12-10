import { describe, expect, it } from 'vitest'

import { mountWithPlugins } from '@/tests/utils'

import AnswerOption from '../components/AnswerOption.vue'
import QuestionCard from '../components/QuestionCard.vue'
import TriviaProgress from '../components/TriviaProgress.vue'
import TriviaResult from '../components/TriviaResult.vue'
import type { ChoiceState } from '../types'
import { answerTo, finishedGame, makeGame, questions } from './fixtures'

describe('AnswerOption', () => {
  it('emits select when clicked', async () => {
    const wrapper = mountWithPlugins(AnswerOption, {
      props: { text: 'Cluj', letter: 'A', state: 'idle' },
    })
    await wrapper.trigger('click')
    expect(wrapper.emitted('select')).toHaveLength(1)
  })

  it.each<[ChoiceState, string, string | null]>([
    ['correct', 'answer-option--correct', 'Răspuns corect'],
    ['wrong', 'answer-option--wrong', 'Răspuns greșit'],
    ['dimmed', 'answer-option--dimmed', null],
  ])('shows the %s state', (state, cssClass, label) => {
    const wrapper = mountWithPlugins(AnswerOption, {
      props: { text: 'Cluj', letter: 'A', state, disabled: true },
    })
    expect(wrapper.classes()).toContain(cssClass)
    expect(wrapper.attributes('disabled')).toBeDefined()
    if (label) expect(wrapper.text()).toContain(label)
  })
})

describe('QuestionCard', () => {
  const question = questions[0]!

  it('shows the category, the question and its four choices', () => {
    const wrapper = mountWithPlugins(QuestionCard, {
      props: { question, choiceState: () => 'idle', selected: null },
    })
    expect(wrapper.find('[data-test="category"]').text()).toBe('Istorie')
    expect(wrapper.find('[data-test="question-text"]').text()).toBe('Question 1?')
    const options = wrapper.findAll('[data-test="answer-option"]')
    expect(options.map((option) => option.text())).toEqual([
      'AChoice 1.1',
      'BChoice 1.2',
      'CChoice 1.3',
      'DChoice 1.4',
    ])
  })

  it('emits the chosen choice id', async () => {
    const wrapper = mountWithPlugins(QuestionCard, {
      props: { question, choiceState: () => 'idle', selected: null },
    })
    await wrapper.findAll('[data-test="answer-option"]')[2]!.trigger('click')
    expect(wrapper.emitted('choose')).toEqual([[13]])
  })

  it('draws each choice with its state', () => {
    const wrapper = mountWithPlugins(QuestionCard, {
      props: {
        question,
        choiceState: (id: number) => (id === 11 ? 'correct' : id === 12 ? 'wrong' : 'dimmed'),
        selected: null,
        disabled: true,
      },
    })
    const classes = wrapper.findAll('[data-test="answer-option"]').map((option) => option.classes())
    expect(classes[0]).toContain('answer-option--correct')
    expect(classes[1]).toContain('answer-option--wrong')
    expect(classes[2]).toContain('answer-option--dimmed')
  })
})

describe('TriviaProgress', () => {
  it('shows the question number and a dot per outcome', () => {
    const wrapper = mountWithPlugins(TriviaProgress, {
      props: {
        current: 3,
        total: 5,
        outcomes: ['correct', 'wrong', 'pending', 'pending', 'pending'],
      },
    })
    expect(wrapper.find('[data-test="progress"]').text()).toBe('Întrebarea 3/5')
    const dots = wrapper.findAll('[data-test="progress-dot"]')
    expect(dots).toHaveLength(5)
    expect(dots[0]!.classes()).toContain('trivia-progress__dot--correct')
    expect(dots[1]!.classes()).toContain('trivia-progress__dot--wrong')
    expect(dots[2]!.classes()).toContain('trivia-progress__dot--current')
  })
})

describe('TriviaResult', () => {
  it('shows the score out of 5, the time and each question with its correct answer', () => {
    const wrapper = mountWithPlugins(TriviaResult, {
      props: { game: finishedGame([true, false, true, true, false], 83_000) },
    })
    expect(wrapper.text()).toContain('3/5')
    expect(wrapper.text()).toContain('1:23')
    expect(wrapper.find('[data-test="result-title"]').text()).toBe('Quiz terminat!')
    const rows = wrapper.findAll('[data-test="result-row"]')
    expect(rows).toHaveLength(5)
    expect(rows[1]!.classes()).toContain('trivia-result__row--wrong')
    expect(rows[1]!.text()).toContain('Choice 2.1')
  })

  it('shows the questions left unanswered after giving up, with their correct answer', () => {
    const game = makeGame({
      status: 'completed',
      given_up: true,
      answers: [answerTo(1, true), answerTo(2, false)],
      score: 1,
      solved: false,
      duration_ms: 20_000,
      solution: questions.map((question) => ({
        question: question.id,
        correct_choice: question.id * 10 + 1,
      })),
    })
    const wrapper = mountWithPlugins(TriviaResult, { props: { game } })

    expect(wrapper.find('[data-test="result-title"]').text()).toBe('Ai renunțat')
    expect(wrapper.text()).toContain('1/5')
    const rows = wrapper.findAll('[data-test="result-row"]')
    expect(rows.map((row) => row.attributes('aria-label'))).toEqual([
      'Răspuns corect',
      'Răspuns greșit',
      'Fără răspuns',
      'Fără răspuns',
      'Fără răspuns',
    ])
    expect(rows[4]!.classes()).toContain('trivia-result__row--unanswered')
    expect(rows[4]!.text()).toContain('Choice 5.1')
  })

  it('celebrates a perfect quiz', () => {
    const wrapper = mountWithPlugins(TriviaResult, {
      props: { game: finishedGame([true, true, true, true, true]) },
    })
    expect(wrapper.text()).toContain('5/5')
    expect(wrapper.find('[data-test="result-title"]').text()).toContain('Perfect')
  })

  it('shows half points and marks the questions answered with a hint', () => {
    const finished = finishedGame([true, true, true, true, true])
    const game = {
      ...finished,
      answers: finished.answers.map((answer, index) => ({ ...answer, hinted: index === 0 })),
      hints: [{ question: 1, removed: [12, 13] }],
      score: 4.5,
    }
    const wrapper = mountWithPlugins(TriviaResult, { props: { game } })

    expect(wrapper.text()).toContain('4,5/5')
    expect(wrapper.findAll('[data-test="result-hinted"]')).toHaveLength(1)
    expect(wrapper.find('[data-test="result-hints"]').text()).toContain('1 indiciu')
  })
})
