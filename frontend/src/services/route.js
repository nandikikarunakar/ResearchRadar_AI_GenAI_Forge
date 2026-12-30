// Keep searches in the fragment so no query or private notes enter server access logs.
const categories = ['ai', 'cs', 'security', 'robotics', 'science', 'health']
export function readRoute(hash = location.hash) {
  const state = new URLSearchParams(hash.slice(1))
  const filter = categories.includes(state.get('field')) ? state.get('field') : ''
  const view = ['saved', 'about'].includes(state.get('view')) ? state.get('view') : filter || 'home'
  const listing = !['saved', 'about'].includes(view)
  const rawDay = state.get('day') || ''
  const parsedDay = /^\d{4}-\d{2}-\d{2}$/.test(rawDay) && new Date(rawDay + 'T00:00:00Z')
  const day =
    listing &&
    parsedDay &&
    Number.isFinite(parsedDay.getTime()) &&
    parsedDay.toISOString().slice(0, 10) === rawDay
      ? rawDay
      : ''
  const page = Number(state.get('page'))
  return {
    view,
    day,
    ...(day ? { zone: state.get('zone') === 'IST' ? 'IST' : 'UTC' } : {}),
    filter,
    query: listing ? (state.get('q') || '').slice(0, 150) : '',
    sort: state.get('sort') === 'oldest' ? 'oldest' : 'newest',
    page: listing && Number.isInteger(page) && page >= 1 && page <= 100 ? page : 1,
  }
}
export function routeHash({ view, query, filter, sort, page, day, zone }) {
  const params = new URLSearchParams()
  if (view === 'saved' || view === 'about') params.set('view', view)
  if (query) params.set('q', query)
  if (day) {
    params.set('day', day)
    params.set('zone', zone || 'UTC')
  }
  if (filter) params.set('field', filter)
  if (sort === 'oldest') params.set('sort', sort)
  if (page > 1) params.set('page', page)
  return params.size ? '#' + params.toString() : ''
}
