import { useCallback, useEffect, useState } from 'react'

export const OFFLINE = 'Cannot connect. The information shown may be old.'

export async function call(role, path, method = 'GET', body) {
  let res
  try {
    res = await fetch('/api' + path, {
      method,
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new Error(OFFLINE)
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    // The session ended: back to the sign in page.
    if (res.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('pts-signed-out'))
    const detail = data && typeof data.detail === 'string' ? data.detail : null
    throw new Error(detail || (res.status >= 500 ? OFFLINE : 'Please check what you entered.'))
  }
  return data
}

// Reads a path again every few seconds. Old answers for another path or role are ignored.
export function usePoll(role, path, ms = 5000) {
  const key = role + path
  const [state, setState] = useState({ key: null, data: null, error: '' })
  const [tick, setTick] = useState(0)

  useEffect(() => {
    if (!path) return
    let live = true
    const load = () => call(role, path)
      .then((data) => live && setState({ key, data, error: '' }))
      .catch((e) => live && setState((s) => ({ key, data: s.key === key ? s.data : null, error: e.message })))
    load()
    const timer = setInterval(load, ms)
    return () => { live = false; clearInterval(timer) }
  }, [role, path, ms, key, tick])

  const reload = useCallback(() => setTick((t) => t + 1), [])
  const fresh = state.key === key
  return { data: fresh ? state.data : null, error: fresh ? state.error : '', reload }
}

export const time = (iso) => (iso ? new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) : '')
export const day = (iso) => new Date(iso + 'T12:00:00').toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })

export function stateOf(step) {
  if (step.delayed) return { id: 'late', label: 'Delayed' }
  if (step.missing) return { id: 'missing', label: 'Update missing' }
  return {
    done: { id: 'done', label: 'Done' },
    in_progress: { id: 'now', label: 'In progress' },
    not_needed: { id: 'skip', label: 'Not needed' },
    pending: { id: 'wait', label: 'Waiting' },
  }[step.status]
}
