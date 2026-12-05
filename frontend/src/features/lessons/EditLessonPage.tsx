import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useParams } from 'react-router-dom'
import { ApiError, errorMessage } from '../../shared/api/client'
import type { SessionRequest } from '../auth/AuthProvider'
import { EditTextTrigger } from '../courses/EditTextTrigger'
import { OwnedCoursePage } from '../courses/OwnedCoursePage'
import { useResource } from '../courses/useResource'
import { LessonContentEditor } from './LessonContentEditor'
import type { Lesson } from './LessonMarkdown'
import { lessonTitleLimit } from './lessonLimits'

export function EditLessonPage() {
  const { lessonId = '' } = useParams()
  return <OwnedCoursePage mode="edit-lesson">{(course, courseId, request) =>
    /^\d+$/.test(lessonId)
      ? <LessonEditor key={`${course.author_id}/${courseId}/${lessonId}`}
        courseId={courseId} lessonId={lessonId} request={request} />
      : <h1>Урок не найден</h1>
  }</OwnedCoursePage>
}

function LessonEditor({ courseId, lessonId, request }: { courseId: string; lessonId: string; request: SessionRequest }) {
  const path = `/courses/${courseId}/lessons/${lessonId}`
  const { result, retry } = useResource<Lesson>(path, request)
  if (result.status === 'loading') return <p className="loading" role="status">Загружаем урок…</p>
  if (result.status === 'error') {
    if (result.error instanceof ApiError) {
      if (result.error.status === 403) return <h1>Редактирование урока недоступно</h1>
      if (result.error.status === 404) return <h1>Урок не найден</h1>
    }
    return <div className="lesson-feedback">
      <p role="alert">Не удалось загрузить урок.</p><button onClick={retry}>Повторить</button>
    </div>
  }

  const lesson = result.data
  return <>
    <header className="glass-card lesson-header">
      <p className="lesson-number">Урок {lesson.position}</p>
      <LessonTitleEditor title={lesson.title} path={path} request={request} />
    </header>
    <LessonContentEditor initialBlocks={lesson.contents} path={path} courseId={courseId} lessonId={lesson.id} request={request} />
  </>
}

function LessonTitleEditor({ title, path, request }: { title: string; path: string; request: SessionRequest }) {
  const [saved, setSaved] = useState(title)
  const [draft, setDraft] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const inFlight = useRef<AbortController | null>(null)
  useEffect(() => () => inFlight.current?.abort(), [])

  if (draft === null) return <EditTextTrigger heading value={saved} onEdit={() => setDraft(saved)} />

  const value = draft.trim()
  const length = Array.from(value).length
  const changed = value !== saved
  const invalid = length === 0 || length > lessonTitleLimit

  function close() {
    setDraft(null)
    setError('')
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!changed || invalid || inFlight.current) return
    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      const updated = await request<{ title: string }>(path, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: value }),
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      setSaved(updated.title)
      close()
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <form className="course-copy-editor" aria-label="Редактирование названия урока" onSubmit={save}>
    <div className="course-writing-field">
      <label htmlFor="edit-lesson-title">Название урока</label>
      <div className="course-text-entry">
        <input id="edit-lesson-title" value={draft} disabled={pending} autoFocus
          aria-invalid={invalid} aria-describedby="edit-lesson-title-count"
          onChange={event => setDraft(event.currentTarget.value)} />
        <small id="edit-lesson-title-count" className="course-field-count" data-over-limit={length > lessonTitleLimit}>
          {length}/{lessonTitleLimit}
        </small>
      </div>
      {invalid && <p role="alert">Название должно содержать от 1 до {lessonTitleLimit} символов.</p>}
    </div>
    {error && <p className="form-message" role="alert">{error}</p>}
    <div className="course-edit-actions">
      {changed && <button type="submit" disabled={pending || invalid}>{pending ? 'Сохраняем…' : 'Сохранить'}</button>}
      <button type="button" disabled={pending} onClick={close}>Отмена</button>
    </div>
  </form>
}
