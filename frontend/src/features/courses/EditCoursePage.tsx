import { Link, useParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { useAuth } from '../auth/AuthProvider'
import type { Course } from './Courses'
import { useResource } from './useResource'

export function EditCoursePage() {
  const { courseId = '' } = useParams()
  const { session, restore } = useAuth()
  const validCourseId = /^\d+$/.test(courseId)
  const coursePath = validCourseId && session.status === 'authenticated' ? `/courses/${courseId}` : null
  const { result, retry } = useResource<Course>(coursePath)
  const courseNotFound = result.status === 'error' && result.error instanceof ApiError && result.error.status === 404

  if (!validCourseId || courseNotFound) return <main className="container"><section className="missing">
    <h1>Курс не найден</h1>
    <Link className="glass-button back" to="/">← К каталогу</Link>
  </section></main>

  return <main className="container"><article className="course-panel">
    <Link className="glass-button back" to={`/courses/${courseId}`}>← К курсу</Link>
    <section className="glass-card course-intro">
      <h1>Редактирование курса</h1>
      {session.status === 'loading' && <p className="loading" role="status">Восстанавливаем сессию…</p>}
      {session.status === 'error' && <div className="notice">
        <p role="alert">Не удалось восстановить сессию.</p>
        <button onClick={restore}>Повторить вход</button>
      </div>}
      {session.status === 'guest' && <p><Link to="/login">Войдите</Link>, чтобы редактировать курс.</p>}
      {session.status === 'authenticated' && <>
        {result.status === 'loading' && <p className="loading" role="status">Проверяем право на редактирование…</p>}
        {result.status === 'error' && <div className="notice">
          <p role="alert">Не удалось проверить право на редактирование.</p>
          <button onClick={retry}>Повторить проверку</button>
        </div>}
        {result.status === 'success' && (result.data.author_id === session.userId
          ? <p>Редактор курса пока в разработке.</p>
          : <p>Редактировать курс может только его автор.</p>)}
      </>}
    </section>
  </article></main>
}
