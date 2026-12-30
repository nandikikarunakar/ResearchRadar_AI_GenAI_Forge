// Only arXiv submission timestamps can move between days. Older bookmarks have a UTC date only.
const timeZone = (zone) => (zone === 'UTC' ? 'UTC' : 'Asia/Kolkata')
export const dayInZone = (value, zone) =>
  new Intl.DateTimeFormat('sv-SE', {
    timeZone: timeZone(zone),
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date(value))
export function paperDay(p, zone) {
  return p.submitted_at && Number.isFinite(Date.parse(p.submitted_at))
    ? dayInZone(p.submitted_at, zone)
    : p.published
}
export function dateLabel(day, weekday = false) {
  return new Date(day + 'T00:00:00Z').toLocaleDateString('en-IN', {
    timeZone: 'UTC',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    ...(weekday ? { weekday: 'short' } : {}),
  })
}
export function paperLabel(p, zone) {
  return dateLabel(paperDay(p, zone)) + (!p.submitted_at && zone !== 'UTC' ? ' UTC' : '')
}
export function quotaTime(seconds) {
  if (!seconds) return '5:30 AM IST (00:00 UTC)'
  const instant = new Date(seconds * 1000)
  const format = (zone, hour12) =>
    instant
      .toLocaleTimeString('en-US', {
        timeZone: timeZone(zone),
        hour: hour12 ? 'numeric' : '2-digit',
        minute: '2-digit',
        hourCycle: hour12 ? 'h12' : 'h23',
      })
      .replace(/\s+/g, ' ')
  return format('IST', true) + ' IST (' + format('UTC', false) + ' UTC)'
}
export function preferredZone() {
  try {
    return localStorage.getItem('rr.zone') === 'UTC' ? 'UTC' : 'IST'
  } catch {
    return 'IST'
  }
}
