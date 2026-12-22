// Calendar helpers for the archive. Days are `YYYY-MM-DD` and months `YYYY-MM`, read as
// calendar days in UTC so that no time zone can move them to the day before.

function parts(value: string): [number, number] {
  const [year, month] = value.split('-').map(Number) as [number, number]
  return [year, month]
}

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

/** The month (`YYYY-MM`) a day belongs to. */
export function monthOf(isoDate: string): string {
  return isoDate.slice(0, 7)
}

/** The month `by` months after `month` (before it when negative). */
export function shiftMonth(month: string, by: number): string {
  const [year, index] = parts(month)
  const date = new Date(Date.UTC(year, index - 1 + by, 1))
  return `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}`
}

/**
 * The month's days in weeks from Monday to Sunday, as in Romania. `null` fills the days before
 * the 1st and after the last day.
 */
export function monthWeeks(month: string): (string | null)[][] {
  const [year, index] = parts(month)
  const lead = (new Date(Date.UTC(year, index - 1, 1)).getUTCDay() + 6) % 7
  const length = new Date(Date.UTC(year, index, 0)).getUTCDate()
  const cells: (string | null)[] = Array.from({ length: lead }, () => null)
  for (let day = 1; day <= length; day++) cells.push(`${month}-${pad(day)}`)
  while (cells.length % 7) cells.push(null)
  const weeks: (string | null)[][] = []
  for (let at = 0; at < cells.length; at += 7) weeks.push(cells.slice(at, at + 7))
  return weeks
}

/** "Decembrie 2026" for `2026-12` in `ro`. */
export function formatMonth(month: string, locale: string): string {
  const [year, index] = parts(month)
  const text = new Intl.DateTimeFormat(locale, {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(Date.UTC(year, index - 1, 1)))
  return text.charAt(0).toLocaleUpperCase(locale) + text.slice(1)
}

/** The short weekday names from Monday to Sunday: "lun", "mar", ... in `ro`. */
export function weekdayNames(locale: string): string[] {
  const format = new Intl.DateTimeFormat(locale, { weekday: 'short', timeZone: 'UTC' })
  // 1 January 2024 was a Monday.
  return Array.from({ length: 7 }, (_, day) =>
    format.format(new Date(Date.UTC(2024, 0, 1 + day))).replace(/\.$/, ''),
  )
}
