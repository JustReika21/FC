import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError, post } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import { useResource, useInvalidateResource } from '../courses/useResource'
import type { LessonPreview } from './CourseLessons'
import { LessonMarkdown, type Lesson, type LessonContent } from './LessonMarkdown'
import { LessonTask } from './LessonTask'
import { LoadingButtonLabel, LoadingRing } from '../../shared/ui/LoadingRing'

function LessonBlock({ block, courseId, lessonId, request }: { block: LessonContent; courseId: string; lessonId: number; request: SessionRequest }) {
  if (block.type === 'text') return block.content.trim()
    ? <div className="glass-card lesson-prose"><LessonMarkdown text={block.content} /></div>
    : null
  return <LessonTask courseId={courseId} lessonId={lessonId} contentId={block.id} request={request} language={block.type === 'python' ? 'Python' : 'Java'}
    content={block.content} starterCode={block.default_code} />
}

function LessonNavigation({ courseId, lesson, request }: { courseId: string; lesson: Lesson; request: SessionRequest }) {
  const coursePath = `/courses/${courseId}`
  const { result, retry } = useResource<LessonPreview[]>(`${coursePath}/lessons`)
  const navigate = useNavigate()
  const { session } = useAuth()
  const invalidate = useInvalidateResource()
  const showToast = useToast()
  const [saved, setSaved] = useState(false)
  const completed = lesson.completed || saved
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(false)
  const inFlight = useRef<AbortController | null>(null)
  useEffect(() => () => { inFlight.current?.abort() }, [])

  if (result.status === 'loading') return <LoadingRing label="Загружаем список уроков" />
  if (result.status === 'error') return <div className="lesson-feedback">
    <p role="alert">Не удалось загрузить список уроков.</p><button onClick={retry}>Повторить</button>
  </div>

  const lessons = [...result.data].sort((a, b) => a.position - b.position)
  const previous = lessons.filter(item => item.position < lesson.position).at(-1)
  const next = lessons.find(item => item.position > lesson.position)
  const nextPath = next ? `${coursePath}/lessons/${next.id}` : null
  const completedLabel = nextPath ? 'Далее' : 'К курсу'

  function navigateForward(path: string) {
    document.documentElement.scrollTop = 0
    navigate(path)
  }

  async function handlePrimaryAction() {
    if (inFlight.current) return
    if (completed) {
      navigateForward(nextPath ?? coursePath)
      return
    }

    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError(false)
    const { signal } = controller
    const lessonPath = `${coursePath}/lessons/${lesson.id}`
    try {
      try {
        await request<null>(`${lessonPath}/completed`, { ...post(), signal })
        if (!signal.aborted) showToast('Урок пройден.')
      } catch (cause) {
        // Если урок завершили в другой вкладке, сервер может вернуть 400.
        if (signal.aborted || !(cause instanceof ApiError && cause.status === 400)) throw cause
        const current = await request<Lesson>(lessonPath, { signal })
        if (!current.completed) throw cause
      }
      if (!signal.aborted) {
        invalidate(lessonPath, request)
        invalidate(`/enrollments/${courseId}`, request)
        if (session.status === 'authenticated') invalidate(`/enrollments/${session.userId}`)
        if (nextPath) navigateForward(nextPath)
        else setSaved(true)
      }
    } catch {
      if (!signal.aborted) setError(true)
    } finally {
      inFlight.current = null
      if (!signal.aborted) setPending(false)
    }
  }

  return <div className="lesson-actions">
    {previous && <Link className="glass-button lesson-previous" to={`${coursePath}/lessons/${previous.id}`}
      onClick={event => {
        if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) document.documentElement.scrollTop = 0
      }}>← Назад</Link>}
    {error && <p role="alert">Не удалось завершить урок. Попробуйте ещё раз.</p>}
    <button type="button" disabled={pending} aria-busy={pending} onClick={handlePrimaryAction}>
      <LoadingButtonLabel pending={pending}>
        {completed ? completedLabel : 'Завершить урок'}
        <span aria-hidden="true">→</span>
      </LoadingButtonLabel>
    </button>
  </div>
}

function LessonView({ courseId, lessonId, request }: { courseId: string; lessonId: string; request: SessionRequest }) {
  const { result, retry } = useResource<Lesson>(`/courses/${courseId}/lessons/${lessonId}`, request)
  if (result.status === 'loading') return <LoadingRing label="Загружаем урок" size="page" />
  if (result.status === 'error') {
    if (result.error instanceof ApiError) {
      if (result.error.status === 403) return <h1>Урок недоступен</h1>
      if (result.error.status === 404) return <h1>Урок не найден</h1>
    }
    return <div className="lesson-feedback"><p role="alert">Не удалось загрузить урок.</p><button onClick={retry}>Повторить</button></div>
  }
  const lesson = result.data
  const blocks = [...lesson.contents].sort((a, b) => a.position - b.position)
  return <>
    <header className="glass-card lesson-header"><p className="lesson-number">Урок {lesson.position}</p><h1>{lesson.title}</h1></header>
    <div className="lesson-body">
      {blocks.length > 0
        ? blocks.map(block => <LessonBlock key={block.id} block={block} courseId={courseId} lessonId={lesson.id} request={request} />)
        : <p className="lesson-empty">В этом уроке пока нет материалов.</p>}
    </div>
    <footer className="lesson-footer"><LessonNavigation courseId={courseId} lesson={lesson} request={request} /></footer>
  </>
}

export function LessonPage() {
  const { courseId = '', lessonId = '' } = useParams()
  const { session } = useAuth()
  const validCourse = /^\d+$/.test(courseId)
  return <main className="container"><article className="course-panel">
    <Link className="glass-button back" to={validCourse ? `/courses/${courseId}` : '/courses'}>{validCourse ? '← К курсу' : '← К каталогу'}</Link>
    {!validCourse || !/^\d+$/.test(lessonId) ? <h1>Урок не найден</h1> : <>
      {session.status === 'loading' && <LoadingRing label="Проверяем доступ к уроку" size="page" />}
      {session.status === 'error' && <p role="alert">Не удалось проверить доступ к уроку.</p>}
      {session.status === 'guest' && <><h1>Урок недоступен</h1><p><Link to="/login">Войдите</Link>, чтобы открыть урок.</p></>}
      {session.status === 'authenticated' && <LessonView key={`${session.userId}/${courseId}/${lessonId}`} courseId={courseId} lessonId={lessonId} request={session.request} />}
    </>}
  </article></main>
}
