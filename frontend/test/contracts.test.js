import test from 'node:test'
import assert from 'node:assert/strict'
import { readable } from '../src/services/abstract.js'
import { readRoute, routeHash } from '../src/services/route.js'
import { valid } from '../src/services/validation.js'
test('round trip search, sort and filter', () => {
  const r = {
    query: 'a+b & π',
    view: 'ai',
    day: '2026-12-29',
    zone: 'IST',
    filter: 'ai',
    sort: 'oldest',
    page: 7,
  }
  assert.deepEqual(readRoute(routeHash(r)), r)
})
test('ignore invalid page, filter and view', () => {
  assert.deepEqual(readRoute('#page=900&view=unknown&field=unknown'), readRoute(''))
})
test('saved view excludes stray search terms', () => {
  assert.equal(readRoute('#view=saved&q=other').query, '')
})
test('preserve dollar amounts and higher powers', () => {
  assert.equal(readable('Costs $5 and $10, $x^23$'), 'Costs $5 and $10, x^23')
})
test('simple mathematical notation', () => {
  assert.equal(readable('$x^2 + \\alpha^{3}$'), 'x² + α³')
})
test('retain unsupported formulas', () => {
  assert.equal(readable('$\\frac{2}{3}$'), '$\\frac{2}{3}$')
})
test('distinguish empty and malformed feeds', () => {
  assert.ok(valid('research/search', { items: [] }))
  assert.equal(valid('research/latest', { items: [] }), false)
  assert.equal(valid('research/search', { items: [{}] }), false)
})
test('reject incomplete tutor responses', () => {
  for (const endpoint of ['ai/understand', 'ai/summarize', 'ai/chat'])
    assert.equal(valid(endpoint, { answer: '  ' }), false)
})
import { dayInZone, paperDay, paperLabel, quotaTime } from '../src/services/dates.js'
test('India midnight at New Year is the previous evening UTC', () => {
  assert.equal(dayInZone('2026-12-31T18:29:59Z', 'IST'), '2026-12-31')
  assert.equal(dayInZone('2026-12-31T18:30:00Z', 'IST'), '2027-01-01')
  assert.equal(dayInZone('2026-12-31T18:30:00Z', 'UTC'), '2026-12-31')
})
test('Quota reset labels show the same instant', () => {
  assert.equal(quotaTime(Date.parse('2026-12-31T00:00:00Z') / 1000), '5:30 AM IST (00:00 UTC)')
})
test('Handle date-only bookmarks, exact paper dates and older links', () => {
  const p = { published: '2026-12-31' }
  assert.match(paperLabel(p, 'IST'), /UTC$/)
  assert.equal(paperDay({ ...p, submitted_at: '2026-12-31T21:51:33Z' }, 'IST'), '2027-01-01')
  assert.equal(readRoute('#day=2024-01-31').zone, 'UTC')
})
