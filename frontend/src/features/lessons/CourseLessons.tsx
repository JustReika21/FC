import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthProvider'

export type LessonPreview = { id: number; title: string; position: number }
type ListProps = { courseId: string; lessons: LessonPreview[]; editable?: boolean }
type LessonStatus = 'completed' | 'available' | 'locked' | 'edit'

function statusFor(position: number, completed: number | null): LessonStatus {
  if (completed === null || position > completed + 1) return 'locked'
  if (completed > 0 && position <= completed) return 'completed'
  return 'available'
}

function LessonRow({ lesson, courseId, status }: { lesson: LessonPreview; courseId: string; status: LessonStatus }) {
  const editing = status === 'edit'
  const open = editing || status === 'available' || status === 'completed'
  const className = `lesson-row lesson-${editing ? 'available' : status}`
  const path = `/courses/${courseId}/lessons/${lesson.id}`
  const labels = { completed: 'Пройден', available: 'Доступен', locked: 'Закрыт', edit: 'Изменить' }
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

function LessonRows({ lessons, courseId, completed = null, editable }: ListProps & { completed?: number | null }) {
  return <ol className="plain-list lessons" role="list">{[...lessons].sort((a, b) => a.position - b.position).map(lesson =>
    <LessonRow key={lesson.id} lesson={lesson} courseId={courseId}
      status={editable ? 'edit' : statusFor(lesson.position, completed)} />
  )}</ol>
}

export function CourseLessons({ completed, ...props }: ListProps & { completed?: number | null }) {
  const { session } = useAuth()
  if (props.editable) return <LessonRows {...props} />
  return <>
    {session.status === 'guest' && <p><Link to="/login">Войдите</Link>, чтобы получить доступ к своим урокам.</p>}
    {session.status === 'authenticated' && completed === null && <p>Для доступа к урокам нужна запись на курс.</p>}
    <LessonRows {...props} completed={session.status === 'guest' ? null : completed} />
  </>
}
