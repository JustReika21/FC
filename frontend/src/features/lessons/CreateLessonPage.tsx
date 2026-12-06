import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { errorMessage, post } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import type { SessionRequest } from '../auth/AuthProvider'
import { CourseFieldHelp } from '../courses/CourseFieldHelp'
import { courseLessonLimit } from '../courses/courseLimits'
import { OwnedCoursePage } from '../courses/OwnedCoursePage'
import { useResource, useInvalidateResource } from '../courses/useResource'
import type { LessonPreview } from './CourseLessons'
import { lessonTitleLimit } from './lessonLimits'
import { LoadingButtonLabel, LoadingRing } from '../../shared/ui/LoadingRing'

export function CreateLessonPage() {
  return <OwnedCoursePage mode="new-lesson">{(_, courseId, request) =>
    <CreateLessonForm key={courseId} courseId={courseId} request={request} />
  }</OwnedCoursePage>
}

function CreateLessonForm({ courseId, request }: { courseId: string; request: SessionRequest }) {
  const navigate = useNavigate()
  const showToast = useToast()
  const { result, refreshing, retry } = useResource<LessonPreview[]>(`/courses/${courseId}/lessons`)
  const invalidate = useInvalidateResource()
  const [titleInput, setTitleInput] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const inFlight = useRef<AbortController | null>(null)
  const title = titleInput.trim()
  const length = Array.from(title).length
  const limitReached = result.status === 'success' && result.data.length >= courseLessonLimit
  const canCreate = result.status === 'success' && !refreshing && !limitReached

  useEffect(() => () => inFlight.current?.abort(), [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canCreate || inFlight.current) return
    if (length === 0 || length > lessonTitleLimit) {
      setError(`Название должно содержать от 1 до ${lessonTitleLimit} символов.`)
      return
    }

    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      await request<{ id: number }>(`/courses/${courseId}/lessons`, {
        // Сервис ограничивает запрошенную позицию номером последнего урока плюс один.
        ...post({ title, position: courseLessonLimit }),
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      showToast('Урок создан.')
      invalidate(`/courses/${courseId}/lessons`)
      invalidate(`/courses/${courseId}`)
      navigate(`/courses/${courseId}/edit`, { replace: true })
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <form className="lesson-composer" aria-label="Создание урока" onSubmit={submit}>
    <div className="glass-card course-writing-field">
      <div className="course-field-label">
        <label htmlFor="lesson-title">Название урока</label>
        <CourseFieldHelp id="lesson-title-hint" label="Название урока">
          Название обязательно. От 1 до {lessonTitleLimit} символов.
        </CourseFieldHelp>
      </div>
      <div className="course-text-entry">
        <input id="lesson-title" name="title" placeholder="Введение" value={titleInput} required
          disabled={pending || limitReached} aria-describedby="lesson-title-hint lesson-title-count"
          onChange={event => setTitleInput(event.currentTarget.value)} />
        <small id="lesson-title-count" className="course-field-count" data-over-limit={length > lessonTitleLimit}>
          {length}/{lessonTitleLimit}
        </small>
      </div>
    </div>
    <div className="course-form-actions">
      {result.status === 'loading' && <LoadingRing label="Загружаем уроки" />}
      {result.status === 'error' && <div className="notice">
        <p role="alert">Не удалось загрузить уроки.</p><button type="button" onClick={retry}>Повторить</button>
      </div>}
      {limitReached && <p role="status">Достигнут лимит уроков ({courseLessonLimit}).</p>}
      {error && <p className="form-message" role="alert">{error}</p>}
      <button className="glass-button course-submit" type="submit" disabled={!canCreate || pending} aria-busy={pending}>
        <LoadingButtonLabel pending={pending}>Создать урок <span className="course-submit-arrow" aria-hidden="true">→</span></LoadingButtonLabel>
      </button>
    </div>
  </form>
}
