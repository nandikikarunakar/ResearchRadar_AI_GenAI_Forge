const text = (v) => typeof v === 'string' && v.trim().length > 0
const strings = (v) => Array.isArray(v) && v.length > 0 && v.every(text)
export function isPaper(p) {
  return (
    text(p?.id) &&
    text(p.title) &&
    text(p.abstract) &&
    strings(p.authors) &&
    text(p.published) &&
    Number.isFinite(Date.parse(p.published)) &&
    text(p.category) &&
    text(p.code) &&
    text(p.source) &&
    text(p.url) &&
    /^https:\/\/arxiv\.org\/abs\/[\w./-]+$/.test(p.url)
  )
}
export function valid(endpoint, d) {
  if (!d || typeof d !== 'object') return false
  if (endpoint === 'auth/profile') return d.ok === true && text(d.display_name)
  if (endpoint === 'auth/me')
    return (d.user === null || text(d.user?.username)) && typeof d.hosted === 'boolean'
  if (endpoint === 'auth/register' || endpoint === 'auth/recover') return text(d.recovery)
  if (endpoint === 'library' || endpoint.startsWith('research/'))
    return (
      Array.isArray(d.items) &&
      d.items.every(isPaper) &&
      (endpoint !== 'research/latest' ||
        (Array.isArray(d.topics) &&
          d.topics.every((t) => text(t?.name) && Number.isFinite(t.count))))
    )
  if (endpoint === 'ai/chat') return text(d.answer)
  if (endpoint.startsWith('ai/')) {
    const full = endpoint === 'ai/understand'
    const fields = full
      ? ['simple', 'problem', 'method', 'findings', 'applications', 'limitations', 'relevance']
      : ['sentence', 'problem', 'solution', 'applications']
    const list = full ? d.takeaways : d.points,
      terms = full ? d.glossary : d.terminology
    return (
      fields.every((f) => text(d[f])) &&
      strings(list) &&
      list.length === 5 &&
      Array.isArray(terms) &&
      terms.length > 0 &&
      terms.every((t) => text(t?.term) && text(t?.meaning))
    )
  }
  return d.ok === true
}
