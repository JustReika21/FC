import { useCallback } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import { useResource } from '../courses/useResource'

export type LessonPreview = { id: number; title: string; position: number }
type ListProps = { courseId: string; lessons: LessonPreview[]; editable?: boolean }
type LessonStatus = 'completed' | 'available' | 'locked' | 'pending' | 'edit'

function statusFor(position: number, completed: number | null | undefined): LessonStatus {
  if (completed === undefined) return 'pending'
  if (completed === null || position > completed + 1) return 'locked'
  if (completed > 0 && position <= completed) return 'completed'
  return 'available'
}

function LessonRow({ lesson, courseId, status }: { lesson: LessonPreview; courseId: string; status: LessonStatus }) {
  const editing = status === 'edit'
  const open = editing || status === 'available' || status === 'completed'
  const className = `lesson-row lesson-${editing ? 'available' : status}`
  const path = `/courses/${courseId}/lessons/${lesson.id}`
  const labels = { completed: 'Пройден', available: 'Доступен', locked: 'Закрыт', pending: '', edit: 'Изменить' }
  const content = <>
    <span className="lesson-name">
      <span className="lesson-number">Урок {lesson.position}</span>
      <span className="lesson-title">
        {status === 'locked' && <svg className="lesson-lock" aria-hidden="true" width="16" height="16" viewBox="0 0 24 24"
          fill="none" stroke="currentColor" strokeWidth="1.8">
          <rect x="4.5" y="10" width="15" height="11" rx="3" /><path d="M8 10V7a4 4 0 0 1 8 0v3" />
        </svg>}
        {lesson.title}
      </span>
    </span>
    <span className="lesson-status">{labels[status]}
      {open && <span className="lesson-arrow" aria-hidden="true">→</span>}
    </span>
  </>
  return <li>{open
    ? <Link className={className} to={editing ? `${path}/edit` : path}>{content}</Link>
    : <div className={className}>{content}</div>}
  </li>
}

function LessonRows({ lessons, courseId, completed, editable }: ListProps & { completed?: number | null }) {
  return <ol className="plain-list lessons" role="list">{[...lessons].sort((a, b) => a.position - b.position).map(lesson =>
    <LessonRow key={lesson.id} lesson={lesson} courseId={courseId}
      status={editable ? 'edit' : statusFor(lesson.position, completed)} />
  )}</ol>
}

function EnrolledLessons({ get, ...props }: ListProps & { get: SessionRequest }) {
  const load = useCallback(async (path: string, options: RequestInit = {}) => {
    const count = await get<number>(`${path}/total_completed_lessons`, options)
    if (count === 0) {
      // Счётчик также равен нулю, когда пользователь ещё не записан.
      try {
        await get<number>(`${path}/progress`, options)
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null
        throw error
      }
    }
    return count
  }, [get])
  const { result, retry } = useResource<number | null>(`/enrollments/${props.courseId}`, load)
  return <>
    {result.status === 'loading' && <p className="loading" role="status">Проверяем доступ к урокам…</p>}
    {result.status === 'error' && <div className="lesson-feedback">
      <p role="alert">Не удалось проверить доступ к урокам.</p><button onClick={retry}>Повторить</button>
    </div>}
    {result.status === 'success' && result.data === null && <p>Для доступа к урокам нужна запись на курс.</p>}
    <LessonRows {...props} completed={result.status === 'success' ? result.data : undefined} />
  </>
}

export function CourseLessons(props: ListProps) {
  const { session } = useAuth()
  if (props.editable) return <LessonRows {...props} />
  if (session.status === 'authenticated') return <EnrolledLessons {...props} get={session.request} />
  return <>
    {session.status === 'guest' && <p><Link to="/login">Войдите</Link>, чтобы получить доступ к своим урокам.</p>}
    <LessonRows {...props} completed={session.status === 'guest' ? null : undefined} />
  </>
}
