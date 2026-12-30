import { valid } from './validation'
export async function api(endpoint, body, signal) {
  const abort = new AbortController()
  const cancel = () => abort.abort()
  if (signal?.aborted) cancel()
  signal?.addEventListener('abort', cancel, { once: true })
  const timeout = setTimeout(
    cancel,
    endpoint.startsWith('ai/') ? 65000 : endpoint.startsWith('research/') ? 45000 : 20000,
  )
  let response, data
  try {
    response = await fetch('/api/' + endpoint, {
      signal: abort.signal,
      ...(body && {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-ResearchRadar': '1' },
        body: JSON.stringify(body),
      }),
    })
    data = await response.json().catch(() => null)
  } catch (e) {
    if (signal?.aborted) throw e
    throw new Error(
      abort.signal.aborted
        ? 'The request took too long. Please retry.'
        : 'Cannot reach ResearchRadar. Check your connection and the server.',
    )
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort', cancel)
  }
  if (response.status === 401 && !endpoint.startsWith('auth/'))
    window.dispatchEvent(new Event('rr-auth'))
  if (!response.ok)
    throw new Error(
      typeof data?.detail === 'string'
        ? data.detail
        : 'ResearchRadar could not complete the request. Please retry.',
    )
  if (!valid(endpoint, data)) throw new Error('The server returned incomplete data. Please retry.')
  return data
}
