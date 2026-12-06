import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, errorMessage, post } from '../../shared/api/client'
import type { SessionRequest } from '../auth/AuthProvider'
import { useResource, useInvalidateResource } from './useResource'

export function useCourseEnrollment(courseId: string, session?: { userId: number; request: SessionRequest }) {
  const path = `/enrollments/${courseId}`
  const request = session?.request
  const invalidate = useInvalidateResource()
  const inFlight = useRef<AbortController | null>(null)
  const [confirmed, setConfirmed] = useState<number>()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => () => inFlight.current?.abort(), [])

  const load = useCallback(async (path: string, options: RequestInit = {}) => {
    if (!request) return null
    const count = await request<number>(`${path}/total_completed_lessons`, options)
    if (count === 0) {
      // Нулевой счётчик также возвращается, если записи на курс ещё нет.
      try {
        await request<number>(`${path}/progress`, options)
      } catch (cause) {
        if (cause instanceof ApiError && cause.status === 404) return null
        throw cause
      }
    }
    return count
  }, [request])
  const { result, refreshing, retry } = useResource<number | null>(request ? path : null, load, request)
  const completed = confirmed ?? (result.status === 'success' ? result.data : undefined)

  async function enroll() {
    if (!session || completed !== null || refreshing || inFlight.current) return
    const { userId, request } = session

    const controller = new AbortController()
    const { signal } = controller
    inFlight.current = controller
    setPending(true)
    setError('')
    function confirm(count: number) {
      invalidate(path, request)
      invalidate(`/enrollments/${userId}`)
      setConfirmed(count)
      retry()
    }

    try {
      await request<{ id: number }>(path, { ...post(), signal })
      if (!signal.aborted) confirm(0)
    } catch (cause) {
      if (signal.aborted) return
      // Запись могла появиться в другой вкладке или до потери ответа на POST.
      const current = await load(path, { signal }).catch(() => null)
      if (signal.aborted) return
      if (current === null) setError(errorMessage(cause))
      else confirm(current)
    } finally {
      inFlight.current = null
      if (!signal.aborted) setPending(false)
    }
  }

  return { completed, status: result.status, refreshing, retry, enroll, pending, error }
}
