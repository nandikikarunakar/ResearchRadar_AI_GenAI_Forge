import { useState, useEffect, useCallback } from 'react'
import { api } from '../services/api'

export default function useFeed(url) {
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState({})
  useEffect(() => {
    if (!url) return
    const ac = new AbortController()
    api(url, null, ac.signal)
      .then((data) => {
        if (!ac.signal.aborted) setState({ url, attempt, data })
      })
      .catch((e) => {
        if (!ac.signal.aborted) setState({ url, attempt, error: e.message })
      })
    return () => ac.abort()
  }, [url, attempt])
  const current = state.url === url && attempt === state.attempt
  return {
    ...(current ? state : {}),
    loading: !!url && !current,
    retry: useCallback(() => setAttempt((n) => n + 1), []),
  }
}
