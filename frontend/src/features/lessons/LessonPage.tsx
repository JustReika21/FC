import { Children, useEffect, useRef, useState } from 'react'
import Markdown, { type Components } from 'react-markdown'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError, post } from '../../shared/api/client'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import { useResource } from '../courses/useResource'
import type { LessonPreview } from './CourseLessons'
import { LessonTask } from './LessonTask'

type LessonContent = {
  id: number
  position: number
  type: 'text' | 'python' | 'java'
  content: string
  default_code: string | null
}
type Lesson = LessonPreview & { contents: LessonContent[] }

const graphemes = typeof Intl.Segmenter === 'function' ? new Intl.Segmenter() : undefined

function addSoftHyphens(paragraph: string) {
  if (!graphemes) return paragraph
  // У слитных строк и длинных идентификаторов может не быть словарных переносов.
  return paragraph.replace(/[\p{L}\p{M}\p{N}_]{24,}/gu, word =>
    Array.from(graphemes.segment(word), ({ segment }) => segment).join('\u00ad'),
  )
}

const proseComponents: Components = {
  p: ({ children }) => <p>
    {Children.map(children, child => typeof child === 'string' ? addSoftHyphens(child) : child)}
  </p>,
}

function LessonProse({ text }: { text: string }) {
  if (!text.trim()) return null

  const components: Components = {
    ...proseComponents,
    strong: ({ node, children }) => {
      const start = node?.position?.start.offset
      const Tag = start !== undefined && text.startsWith('__', start) ? 'em' : 'strong'
      return <Tag>{children}</Tag>
    },
  }

  return <div className="glass-card lesson-prose">
    <Markdown components={components} skipHtml disallowedElements={['img']}>{text}</Markdown>
  </div>
}

function LessonBlock({ block, lessonId, request }: { block: LessonContent; lessonId: number; request: SessionRequest }) {
  if (block.type === 'text') return <LessonProse text={block.content} />
  return <LessonTask lessonId={lessonId} contentId={block.id} request={request} language={block.type === 'python' ? 'Python' : 'Java'}
    content={block.content} starterCode={block.default_code} />
}

function LessonNavigation({ courseId, lesson, request }: { courseId: string; lesson: Lesson; request: SessionRequest }) {
  const coursePath = `/courses/${courseId}`
  const { result, retry } = useResource<LessonPreview[]>(`${coursePath}/lessons`)
  const navigate = useNavigate()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(false)
  const inFlight = useRef<AbortController | null>(null)
  useEffect(() => () => { inFlight.current?.abort() }, [])

  if (result.status === 'loading') return <p className="loading" role="status">Загружаем список уроков…</p>
  if (result.status === 'error') return <div className="lesson-feedback">
    <p role="alert">Не удалось загрузить список уроков.</p><button onClick={retry}>Повторить</button>
  </div>

  const lessons = [...result.data].sort((a, b) => a.position - b.position)
  const previous = lessons.filter(item => item.position < lesson.position).at(-1)
  const next = lessons.find(item => item.position > lesson.position)
  const nextPath = next ? `${coursePath}/lessons/${next.id}` : coursePath

  async function advance() {
    if (inFlight.current) return
    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError(false)
    const options = { signal: controller.signal }
    const countPath = `/enrollments/${courseId}/total_completed_lessons`
    const isCompleted = (count: number) => count > 0 && lesson.position <= count
    try {
      if (!isCompleted(await request<number>(countPath, options))) {
        try {
          await request(`/lessons/${lesson.id}/completed?course_id=${courseId}`, { ...post(), ...options })
        } catch (cause) {
          // При повторной отметке сервер возвращает 400. Сверяем прогресс перед переходом.
          if (!(cause instanceof ApiError && cause.status === 400)) throw cause
          if (!isCompleted(await request<number>(countPath, options))) throw cause
        }
      }
      if (!controller.signal.aborted) {
        document.documentElement.scrollTop = 0
        navigate(nextPath)
      }
    } catch {
      if (!controller.signal.aborted) setError(true)
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <div className="lesson-actions">
    {previous && <Link className="glass-button lesson-previous" to={`${coursePath}/lessons/${previous.id}`}
      onClick={event => {
        if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) document.documentElement.scrollTop = 0
      }}>← Назад</Link>}
    {error && <p role="alert">Не удалось завершить урок. Попробуйте ещё раз.</p>}
    <button type="button" disabled={pending} onClick={advance}>{pending ? 'Сохраняем…' : next ? 'Далее →' : 'Завершить урок'}</button>
  </div>
}

function LessonView({ courseId, lessonId, request }: { courseId: string; lessonId: string; request: SessionRequest }) {
  const { result, retry } = useResource<Lesson>(`/lessons/${lessonId}?course_id=${courseId}`, request)
  if (result.status === 'loading') return <p className="loading" role="status">Загружаем урок…</p>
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
        ? blocks.map(block => <LessonBlock key={block.id} block={block} lessonId={lesson.id} request={request} />)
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
    <Link className="glass-button back" to={validCourse ? `/courses/${courseId}` : '/'}>{validCourse ? '← К курсу' : '← К каталогу'}</Link>
    {!validCourse || !/^\d+$/.test(lessonId) ? <h1>Урок не найден</h1> : <>
      {session.status === 'loading' && <p className="loading" role="status">Проверяем доступ к уроку…</p>}
      {session.status === 'error' && <p role="alert">Не удалось проверить доступ к уроку.</p>}
      {session.status === 'guest' && <><h1>Урок недоступен</h1><p><Link to="/login">Войдите</Link>, чтобы открыть урок.</p></>}
      {session.status === 'authenticated' && <LessonView key={`${session.userId}/${courseId}/${lessonId}`} courseId={courseId} lessonId={lessonId} request={session.request} />}
    </>}
  </article></main>
}
