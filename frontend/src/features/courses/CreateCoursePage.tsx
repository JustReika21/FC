import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { errorMessage, post } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import { CourseCoverField, type CourseCoverSelection } from './CourseCoverField'
import { CourseFieldHelp } from './CourseFieldHelp'
import { makeCoverFile } from './courseCover'
import { courseTitleLimit as titleLimit, courseDescriptionLimit as descriptionLimit } from './courseLimits'
import { LoadingButtonLabel, LoadingRing } from '../../shared/ui/LoadingRing'
import { useInvalidateResource } from './useResource'

function CreateCourseForm({ request }: { request: SessionRequest }) {
  const navigate = useNavigate()
  const showToast = useToast()
  const invalidate = useInvalidateResource()
  const inFlight = useRef<AbortController | null>(null)
  const [titleInput, setTitleInput] = useState('')
  const [descriptionInput, setDescriptionInput] = useState('')
  const [cover, setCover] = useState<CourseCoverSelection>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const title = titleInput.trim()
  const description = descriptionInput.trim()
  const titleLength = Array.from(title).length
  const descriptionLength = Array.from(description).length

  useEffect(() => () => inFlight.current?.abort(), [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (inFlight.current || cover?.status === 'loading') return

    const data = new FormData(event.currentTarget)
    if (titleLength < 2 || titleLength > titleLimit) {
      setError(`Название должно содержать от 2 до ${titleLimit} символов.`)
      return
    }
    if (descriptionLength > descriptionLimit) {
      setError(`Описание должно содержать не более ${descriptionLimit} символов.`)
      return
    }
    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      let options = post({ title, description: description || null })
      if (cover?.status === 'ready') {
        const file = await makeCoverFile(cover.crop, cover.mimeType).catch(() => null)
        if (controller.signal.aborted) return
        if (!file) {
          setError('Не удалось подготовить обложку. Попробуйте выбрать другое изображение.')
          return
        }
        data.set('title', title)
        if (description) data.set('description', description)
        else data.delete('description')
        data.set('cover', file)
        options = { method: 'POST', body: data }
      }
      const { id } = await request<{ id: number }>('/courses', { ...options, signal: controller.signal })
      if (controller.signal.aborted) return
      invalidate('/courses')
      showToast('Курс создан.')
      navigate(`/courses/${id}`, { replace: true })
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <form className="course-composer" aria-label="Создание курса" onSubmit={submit}>
    <div className="course-copy-fields">
      <div className="glass-card course-writing-field">
        <div className="course-field-label">
          <label htmlFor="course-title">Название курса</label>
          <CourseFieldHelp id="course-title-hint" label="Название курса">
            Название обязательно. От 2 до {titleLimit} символов.
          </CourseFieldHelp>
        </div>
        <div className="course-text-entry">
          <input id="course-title" name="title" placeholder="Основы программирования" required disabled={pending}
            value={titleInput} onChange={event => setTitleInput(event.currentTarget.value)}
            aria-describedby="course-title-hint" />
          <small className="course-field-count" data-over-limit={titleLength > titleLimit}>{titleLength}/{titleLimit}</small>
        </div>
      </div>
      <div className="glass-card course-writing-field">
        <div className="course-field-label">
          <label htmlFor="course-description">Описание</label>
          <CourseFieldHelp id="course-description-hint" label="Описание">
            Описание можно оставить пустым. До {descriptionLimit} символов.
          </CourseFieldHelp>
        </div>
        <div className="course-text-entry">
          <textarea id="course-description" name="description" rows={4} disabled={pending}
            value={descriptionInput} onChange={event => setDescriptionInput(event.currentTarget.value)}
            placeholder="Чему научатся участники курса?" aria-describedby="course-description-hint" />
          <small className="course-field-count" data-over-limit={descriptionLength > descriptionLimit}>{descriptionLength}/{descriptionLimit}</small>
        </div>
      </div>
    </div>
    <CourseCoverField selection={cover} disabled={pending} onChange={setCover} />
    <div className="course-form-actions">
      {error && <p className="form-message" role="alert">{error}</p>}
      <button className="glass-button course-submit" type="submit" disabled={pending || cover?.status === 'loading'} aria-busy={pending}>
        <LoadingButtonLabel pending={pending}>Создать курс <span className="course-submit-arrow" aria-hidden="true">→</span></LoadingButtonLabel>
      </button>
    </div>
  </form>
}

export function CreateCoursePage() {
  const { session } = useAuth()

  return <main className="container create-course-page">
    <Link className="glass-button back" to="/courses">← К каталогу</Link>
    {session.status === 'loading' && <LoadingRing label="Восстанавливаем сессию" size="page" />}
    {session.status === 'guest' && <p className="form-message"><Link to="/login">Войдите</Link>, чтобы создать курс.</p>}
    {session.status === 'authenticated' && <CreateCourseForm request={session.request} />}
  </main>
}
