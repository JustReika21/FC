import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../auth/AuthProvider'
import { useResource } from './useResource'

export function EditCoursePage() {
  const { courseId = '' } = useParams()
  const { session, restore } = useAuth()
  const validCourseId = /^\d+$/.test(courseId)
  const ownerPath = validCourseId && session.status === 'authenticated'
    ? `/courses/${courseId}/is_owner?user_id=${session.userId}`
    : null
  const { result, retry } = useResource<boolean>(ownerPath)

  if (!validCourseId) return <main className="container"><section className="missing">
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
        {result.status === 'success' && (result.data === true
          ? <p>Редактор курса пока в разработке.</p>
          : <p>Редактировать курс может только его автор.</p>)}
      </>}
    </section>
  </article></main>
}
