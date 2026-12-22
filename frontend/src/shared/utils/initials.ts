/**
 * The two letters on a player's avatar: the first letters of the first two words of the name
 * ("Ana Maria" → "AM"), or its first two letters when it is one word ("ana" → "AN").
 */
export function initials(name: string, locale?: string): string {
  const trimmed = name.trim()
  const words = trimmed.split(/\s+/).filter(Boolean)
  const letters = words.length > 1 ? words[0]![0]! + words[1]![0]! : trimmed.slice(0, 2)
  return letters.toLocaleUpperCase(locale)
}
