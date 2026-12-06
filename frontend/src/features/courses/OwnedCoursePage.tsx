import type { ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import type { Course } from './Courses'
import { useResource } from './useResource'
import { LoadingRing } from '../../shared/ui/LoadingRing'

export function OwnedCoursePage({ mode = 'edit-course', children }: {
  mode?: 'edit-course' | 'new-lesson' | 'edit-lesson'
  children: (course: Course, courseId: string, request: SessionRequest, refreshing: boolean) => ReactNode
}) {
  const { courseId = '' } = useParams()
  const { session, restore } = useAuth()
  const validCourseId = /^\d+$/.test(courseId)
  const coursePath = `/courses/${courseId}`
  const { result, refreshing, retry } = useResource<Course>(validCourseId && session.status === 'authenticated' ? coursePath : null)
  const courseNotFound = result.status === 'error' && result.error instanceof ApiError && result.error.status === 404

  if (!validCourseId || courseNotFound) return <main className="container"><section className="missing">
    <h1>Курс не найден</h1>
    <Link className="glass-button back" to="/courses">← К каталогу</Link>
  </section></main>

  const owned = session.status === 'authenticated' && result.status === 'success' && result.data.author_id === session.userId
  const checking = session.status === 'loading' || (session.status === 'authenticated' && result.status === 'loading')
  const courseEditor = mode === 'edit-course'
  const guestMessages = {
    'edit-course': 'чтобы редактировать курс.',
    'new-lesson': 'чтобы создать урок.',
    'edit-lesson': 'чтобы редактировать урок.',
  }
  const deniedMessages = {
    'edit-course': 'Редактировать курс может только его автор.',
    'new-lesson': 'Добавлять уроки может только автор курса.',
    'edit-lesson': 'Редактирование урока недоступно',
  }

  return <main className={mode === 'new-lesson' ? 'container create-course-page' : 'container'}><article className="course-panel">
    <Link className="glass-button back" to={courseEditor ? coursePath : `${coursePath}/edit`}>
      {courseEditor ? '← К курсу' : '← К редактированию курса'}
    </Link>
    {checking ? <LoadingRing size="page"
      label={session.status === 'loading' ? 'Восстанавливаем сессию' : 'Проверяем право на редактирование'} />
      : owned ? children(result.data, courseId, session.request, refreshing) : <section className="glass-card course-intro">
      {courseEditor && <h1>Редактирование курса</h1>}
      {session.status === 'error' && <div className="notice">
        <p role="alert">Не удалось восстановить сессию.</p>
        <button onClick={restore}>Повторить вход</button>
      </div>}
      {session.status === 'guest' && <p><Link to="/login">Войдите</Link>, {guestMessages[mode]}</p>}
      {session.status === 'authenticated' && <>
        {result.status === 'error' && <div className="notice">
          <p role="alert">Не удалось проверить право на редактирование.</p>
          <button onClick={retry}>Повторить проверку</button>
        </div>}
        {result.status === 'success' && (mode === 'edit-lesson'
          ? <h1>{deniedMessages[mode]}</h1>
          : <p>{deniedMessages[mode]}</p>)}
      </>}
    </section>}
  </article></main>
}
