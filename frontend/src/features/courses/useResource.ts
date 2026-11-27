import { useEffect, useState } from 'react'
import { request } from '../../shared/api/client'

type Result<T> = { status: 'loading' } | { status: 'success'; data: T } | { status: 'error'; error: unknown }

export function useResource<T>(path: string | null, load = request<T>) {
  const [attempt, setAttempt] = useState(0)
  const [response, setResponse] = useState<{ path: string; result: Result<T> }>()
  useEffect(() => {
    setResponse(undefined)
    if (path === null) return
    const controller = new AbortController()
    load(path, { signal: controller.signal }).then(
      data => { if (!controller.signal.aborted) setResponse({ path, result: { status: 'success', data } }) },
      error => { if (!controller.signal.aborted) setResponse({ path, result: { status: 'error', error } }) },
    )
    return () => controller.abort()
  }, [path, attempt, load])
  const result: Result<T> = response?.path === path ? response.result : { status: 'loading' }
  return { result, retry: () => setAttempt(n => n + 1) }
}
