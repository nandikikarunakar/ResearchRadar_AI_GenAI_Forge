import { api } from '../services/api'
import { useEffect, useState, useRef } from 'react'
const key = 'researchradar.papers.v1'

function read() {
  try {
    const data = JSON.parse(localStorage.getItem(key) || '[]')
    return data.filter(
      (p) =>
        typeof p?.title === 'string' &&
        Array.isArray(p.authors) &&
        typeof p.abstract === 'string' &&
        typeof p.published === 'string' &&
        /^https:\/\/arxiv\.org\/abs\/[\w./-]+$/.test(p.url),
    )
  } catch {
    return []
  }
}
export default function useSaved(notify, user) {
  const busy = useRef(new Set()),
    sequence = useRef(0)
  const [pending, setPending] = useState(new Set())
  const [browser, setBrowser] = useState(read)
  const [remote, setRemote] = useState([])
  const [loading, setLoading] = useState(!!user)
  const [error, setError] = useState('')
  const saved = user ? remote : browser
  const localOnly = browser.filter((p) => !remote.some((row) => row.id === p.id))
  async function refresh() {
    if (!user) return
    const current = ++sequence.current
    try {
      const response = await api('library')
      if (current !== sequence.current) return
      setRemote(response.items)
      setError('')
      return true
    } catch (e) {
      if (current === sequence.current) setError(e.message)
    } finally {
      setLoading(false)
    }
  }
  useEffect(() => {
    refresh()
    function sync(e) {
      if (e.key === key || !e.key) setBrowser(read())
    }
    window.addEventListener('storage', sync)
    return () => window.removeEventListener('storage', sync)
  }, [])
  async function toggle(p) {
    if (busy.current.has(p.id)) return false
    const current = user ? remote : read()
    const item = current.find((row) => row.id === p.id)
    if (user && item?.note && !confirm('Remove this saved paper and delete its private note?'))
      return
    busy.current.add(p.id)
    setPending(new Set(busy.current))
    try {
      if (user) {
        if (loading || error) throw new Error('Refresh the reading list before making changes.')
        if (item) await api('library/remove', { id: p.id, revision: item.revision })
        else await api('library/save', p)
        if (!(await refresh())) return false
      } else {
        const next = item ? current.filter((row) => row.id !== p.id) : [p, ...current]
        localStorage.setItem(key, JSON.stringify(next))
        setBrowser(next)
      }
      notify(item ? 'Removed from saved research' : 'Saved to your reading list')
      return true
    } catch (e) {
      notify(user ? e.message : 'Could not save. Check browser storage permissions.')
      return false
    } finally {
      busy.current.delete(p.id)
      setPending(new Set(busy.current))
    }
  }
  async function copy() {
    try {
      const batch = []
      let bytes = 0
      for (const p of localOnly) {
        const n = new Blob([JSON.stringify(p)]).size + 1
        if (bytes + n > 150000 || batch.length >= 30) {
          if (batch.length) await api('library/copy', { items: batch })
          batch.length = 0
          bytes = 0
        }
        batch.push(p)
        bytes += n
      }
      if (batch.length) await api('library/copy', { items: batch })
      notify('Copied browser bookmarks. Local copies were kept.')
    } catch (e) {
      notify(e.message)
    } finally {
      await refresh()
    }
  }
  async function saveNote(p, note) {
    await api('library/note', { id: p.id, note, revision: p.revision })
    setRemote((list) =>
      list.map((x) => (x.id === p.id ? { ...x, note, revision: p.revision + 1 } : x)),
    )
  }
  return { saved, pending, toggle, copy, saveNote, localOnly, loading, error, retry: refresh }
}
