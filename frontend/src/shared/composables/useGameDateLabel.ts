import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'

import { useGameDay } from './useGameDay'

/**
 * The line under a game's title: the day of the puzzle ("Vineri, 11 decembrie"), today's in
 * Romania or the archive day being played. Empty for a practice round, whose title already says
 * so and which has no day.
 */
export function useGameDateLabel(practice: MaybeRefOrGetter<boolean | undefined> = false) {
  const { locale } = useI18n()
  const day = useGameDay()

  return computed(() => {
    if (toValue(practice)) return ''
    // An archive day is a calendar date: read it at noon UTC so no time zone moves it.
    const date = day === 'today' ? new Date() : new Date(`${day}T12:00:00Z`)
    const text = new Intl.DateTimeFormat(locale.value, {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      ...(day === 'today' ? {} : { year: 'numeric' }),
      timeZone: 'Europe/Bucharest',
    }).format(date)
    return text.charAt(0).toLocaleUpperCase(locale.value) + text.slice(1)
  })
}
