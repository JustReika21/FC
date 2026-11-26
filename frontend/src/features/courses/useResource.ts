import { useEffect, useState } from 'react'
import { request } from '../../shared/api/client'

type Result<T> = { status: 'loading' } | { status: 'success'; data: T } | { status: 'error'; error: unknown }

export function useResource<T>(path: string) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<Result<T>>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    setResult({ status: 'loading' })
    request<T>(path, { signal: controller.signal }).then(
      data => { if (!controller.signal.aborted) setResult({ status: 'success', data }) },
      error => { if (!controller.signal.aborted) setResult({ status: 'error', error }) },
    )
    return () => controller.abort()
  }, [path, attempt])
  return { result, retry: () => setAttempt(n => n + 1) }
}
