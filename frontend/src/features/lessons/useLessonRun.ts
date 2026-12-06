import { useEffect, useRef, useState } from 'react'
import { errorMessage, post } from '../../shared/api/client'
import type { SessionRequest } from '../auth/AuthProvider'
import { useInvalidateResource } from '../courses/useResource'
import type { Submission } from './LessonAttempts'
import { submissionsPath } from './submissionsPath'

type RunState =
  | { status: 'idle' }
  | { status: 'sending' }
  | { status: 'send-error'; message: string }
  | { status: 'checking'; submission: Submission }
  | { status: 'check-error'; submission: Submission; message: string }
  | { status: 'complete'; submission: Submission }

export function useLessonRun(courseId: string, lessonId: number, contentId: number, request: SessionRequest, open: boolean) {
  const path = submissionsPath(courseId, lessonId, contentId)
  const invalidate = useInvalidateResource()
  const [state, setState] = useState<RunState>({ status: 'idle' })
  const [attemptsRevision, setAttemptsRevision] = useState(0)
  const sending = useRef<AbortController | null>(null)
  const pending = state.status === 'sending' || state.status === 'checking'

  useEffect(() => () => sending.current?.abort(), [])

  useEffect(() => {
    if (!open || state.status !== 'checking') return

    const controller = new AbortController()
    const { submission } = state
    const timer = window.setTimeout(async () => {
      try {
        const current = await request<Submission>(`${path}/${submission.id}`, { signal: controller.signal })
        if (controller.signal.aborted) return

        if (current.status === 'running') setState({ status: 'checking', submission: current })
        else {
          invalidate(`${path}/${current.id}`, request)
          invalidate(`${path}/preview`, request)
          setState({ status: 'complete', submission: current })
          setAttemptsRevision(revision => revision + 1)
        }
      } catch (error) {
        if (!controller.signal.aborted) setState({ status: 'check-error', submission, message: errorMessage(error) })
      }
    }, 1000)

    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [open, path, request, state, invalidate])

  async function run(code: string) {
    if (pending || sending.current || !code.trim()) return

    const controller = new AbortController()
    sending.current = controller
    setState({ status: 'sending' })
    try {
      const submission = await request<Submission>(
        path,
        { ...post({ code, language: 'python' }), signal: controller.signal },
      )
      if (controller.signal.aborted) return

      invalidate(`${path}/preview`, request)
      setState({ status: submission.status === 'running' ? 'checking' : 'complete', submission })
      setAttemptsRevision(revision => revision + 1)
    } catch (error) {
      if (!controller.signal.aborted) setState({ status: 'send-error', message: errorMessage(error) })
    } finally {
      sending.current = null
    }
  }

  function retryCheck() {
    if (state.status === 'check-error') setState({ status: 'checking', submission: state.submission })
  }

  return { state, pending, run, retryCheck, attemptsRevision }
}
