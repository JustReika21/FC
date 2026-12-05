import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useParams } from 'react-router-dom'
import { ApiError, errorMessage } from '../../shared/api/client'
import type { SessionRequest } from '../auth/AuthProvider'
import { EditTextTrigger } from '../courses/EditTextTrigger'
import { OwnedCoursePage } from '../courses/OwnedCoursePage'
import { useResource } from '../courses/useResource'
import { LessonMarkdown, type Lesson } from './LessonMarkdown'
import { lessonTitleLimit } from './lessonLimits'

export function EditLessonPage() {
  const { lessonId = '' } = useParams()
  return <OwnedCoursePage mode="edit-lesson">{(course, courseId, request) =>
    /^\d+$/.test(lessonId)
      ? <LessonEditor key={`${course.author_id}/${courseId}/${lessonId}`}
        path={`/courses/${courseId}/lessons/${lessonId}`} request={request} />
      : <h1>Урок не найден</h1>
  }</OwnedCoursePage>
}

function LessonEditor({ path, request }: { path: string; request: SessionRequest }) {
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
  const blocks = [...lesson.contents].sort((a, b) => a.position - b.position)
  return <>
    <header className="glass-card lesson-header">
      <p className="lesson-number">Урок {lesson.position}</p>
      <LessonTitleEditor title={lesson.title} path={path} request={request} />
    </header>
    <div className="lesson-body">
      {blocks.length === 0 && <p className="lesson-empty">В этом уроке пока нет материалов.</p>}
      {blocks.map(block => <div key={block.id} className="glass-card lesson-prose">
        {block.type !== 'text' && <h2>Задание на {block.type === 'python' ? 'Python' : 'Java'}</h2>}
        {block.content.trim()
          ? <LessonMarkdown text={block.content} />
          : <p>{block.type === 'text' ? 'Текстовый блок пуст.' : 'Условие пока не добавлено.'}</p>}
        {block.type !== 'text' && block.default_code && <>
          <h3>Стартовый код</h3><pre><code>{block.default_code}</code></pre>
        </>}
      </div>)}
    </div>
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
