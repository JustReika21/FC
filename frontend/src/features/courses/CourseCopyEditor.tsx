import { useEffect, useRef, useState, type FormEvent } from 'react'
import { errorMessage } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import type { SessionRequest } from '../auth/AuthProvider'
import { CourseDescription } from './CourseDescription'
import { courseDescriptionLimit, courseTitleLimit } from './courseLimits'
import type { Course } from './Courses'
import { EditTextTrigger } from './EditTextTrigger'
import { hyphenateCourseText } from './hyphenateCourseText'
import { LoadingButtonLabel } from '../../shared/ui/LoadingRing'
import { useInvalidateResource, useStorePublicResource } from './useResource'

type Field = 'title' | 'description'

export function CourseCopyEditor({ course, courseId, request, refreshing }: {
  course: Course; courseId: string; request: SessionRequest; refreshing: boolean
}) {
  const showToast = useToast()
  const invalidate = useInvalidateResource()
  const store = useStorePublicResource()
  const [local, setLocal] = useState<{ base: Course; updated: Course }>()
  const saved = local?.base === course ? local.updated : course
  const [titleInput, setTitleInput] = useState<string | null>(null)
  const [descriptionInput, setDescriptionInput] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const inFlight = useRef<AbortController | null>(null)

  useEffect(() => () => inFlight.current?.abort(), [])

  const title = titleInput?.trim() ?? saved.title
  const description = descriptionInput?.trim() ?? saved.description ?? ''
  const descriptionPreview = saved.description || 'Добавить описание'
  const changes: Partial<Record<Field, string>> = {}
  if (titleInput !== null && title !== saved.title) changes.title = title
  if (descriptionInput !== null && description !== (saved.description ?? '')) changes.description = description
  const titleLength = Array.from(title).length
  const descriptionLength = Array.from(description).length
  const invalidTitle = changes.title !== undefined && (titleLength < 2 || titleLength > courseTitleLimit)
  const invalidDescription = changes.description !== undefined && (descriptionLength === 0 || descriptionLength > courseDescriptionLimit)
  const changed = changes.title !== undefined || changes.description !== undefined

  function closeFields() {
    setTitleInput(null)
    setDescriptionInput(null)
    setError('')
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!changed || invalidTitle || invalidDescription || inFlight.current) return

    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      const updated = await request<Course>(`/courses/${courseId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(changes),
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      store(`/courses/${courseId}`, updated)
      invalidate('/courses')
      setLocal({ base: course, updated })
      showToast('Изменения курса сохранены.')
      closeFields()
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <header className="glass-card course-intro">
    <form className="course-copy-editor" aria-label="Редактирование курса" onSubmit={save}>
      {titleInput === null
        ? <EditTextTrigger heading value={saved.title} displayValue={hyphenateCourseText(saved.title)} disabled={pending || refreshing}
          onEdit={() => setTitleInput(saved.title)} />
        : <div className="course-writing-field">
          <label htmlFor="edit-course-title">Название курса</label>
          <div className="course-text-entry">
            <input id="edit-course-title" value={titleInput} disabled={pending} autoFocus
              aria-invalid={invalidTitle} aria-describedby="edit-course-title-count"
              onChange={event => setTitleInput(event.currentTarget.value)} />
            <small id="edit-course-title-count" className="course-field-count" data-over-limit={titleLength > courseTitleLimit}>
              {titleLength}/{courseTitleLimit}
            </small>
          </div>
          {invalidTitle && <p role="alert">Название должно содержать от 2 до {courseTitleLimit} символов.</p>}
        </div>}
      {descriptionInput === null
        ? <CourseDescription value={descriptionPreview} disabled={pending || refreshing}
          onEdit={() => setDescriptionInput(saved.description ?? '')} />
        : <div className="course-writing-field">
          <label htmlFor="edit-course-description">Описание</label>
          <div className="course-text-entry">
            <textarea id="edit-course-description" value={descriptionInput} rows={4} disabled={pending} autoFocus
              aria-invalid={invalidDescription} aria-describedby="edit-course-description-count"
              onChange={event => setDescriptionInput(event.currentTarget.value)} />
            <small id="edit-course-description-count" className="course-field-count" data-over-limit={descriptionLength > courseDescriptionLimit}>
              {descriptionLength}/{courseDescriptionLimit}
            </small>
          </div>
          {invalidDescription && <p role="alert">{descriptionLength === 0
            ? 'Введите описание курса.'
            : `Описание должно содержать не более ${courseDescriptionLimit} символов.`}</p>}
        </div>}
      {error && <p className="form-message" role="alert">{error}</p>}
      {(titleInput !== null || descriptionInput !== null) && <div className="course-edit-actions">
        {changed && <button type="submit" disabled={pending || invalidTitle || invalidDescription} aria-busy={pending}>
          <LoadingButtonLabel pending={pending}>Сохранить</LoadingButtonLabel>
        </button>}
        <button type="button" disabled={pending} onClick={closeFields}>Отмена</button>
      </div>}
    </form>
  </header>
}

