import { createI18n } from 'vue-i18n'

import en from '@/locales/en.json'
import ro from '@/locales/ro.json'

export type AppLocale = 'ro' | 'en'

const STORAGE_KEY = 'dayzle.locale'

function readStoredLocale(): AppLocale {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'en' ? 'en' : 'ro'
  } catch {
    return 'ro'
  }
}

export function storeLocale(locale: AppLocale) {
  try {
    localStorage.setItem(STORAGE_KEY, locale)
  } catch {
    // The choice just isn't remembered, e.g. in a private window.
  }
}

/**
 * Picks a Romanian message's form. With four forms (`zero | one | few | other`) it follows
 * Romanian: "1 zi", "2 zile", "19 zile", "20 de zile", "101 zile", "120 de zile". Fewer forms
 * work as in vue-i18n: `one | other`, or `zero | one | other`.
 */
export function romanianPlural(choice: number, choicesLength: number): number {
  const n = Math.abs(choice)
  if (choicesLength === 4) {
    if (n === 0) return 0
    if (n === 1) return 1
    const rest = n % 100
    return !Number.isInteger(n) || (rest >= 1 && rest <= 19) ? 2 : 3
  }
  if (choicesLength === 3) return n === 0 ? 0 : n === 1 ? 1 : 2
  return n === 1 ? 0 : 1
}

export function createAppI18n() {
  return createI18n({
    legacy: false,
    locale: readStoredLocale(),
    fallbackLocale: 'en',
    messages: { ro, en },
    pluralRules: { ro: romanianPlural },
  })
}
