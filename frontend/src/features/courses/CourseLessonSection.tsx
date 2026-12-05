import { Link } from 'react-router-dom'
import { CourseLessons, type LessonPreview } from '../lessons/CourseLessons'
import { courseLessonLimit } from './courseLimits'
import type { useResource } from './useResource'

export function CourseLessonSection({ courseId, lessons: { result, retry }, editable = false }: {
  courseId: string
  lessons: ReturnType<typeof useResource<LessonPreview[]>>
  editable?: boolean
}) {
  const nextPosition = result.status === 'success' && editable
    ? Math.min(courseLessonLimit, result.data.reduce((last, lesson) => Math.max(last, lesson.position), 0) + 1)
    : null

  return <section className="glass-card lesson-section" aria-labelledby="lesson-heading">
    <h2 id="lesson-heading">Уроки курса</h2>
    {result.status === 'loading' && <p className="loading" role="status">Загружаем уроки…</p>}
    {result.status === 'error' && <div className="notice">
      <p role="alert">Не удалось загрузить уроки.</p><button onClick={retry}>Повторить</button>
    </div>}
    {result.status === 'success' && <>
      {result.data.length > 0
        ? <CourseLessons courseId={courseId} lessons={result.data} editable={editable} />
        : <p>В этом курсе пока нет уроков.</p>}
      {editable && (result.data.length < courseLessonLimit
        ? <Link className="lesson-row lesson-available course-add-lesson" to={`/courses/${courseId}/lessons/new`}>
          <span className="lesson-name">
            <span className="lesson-number">Урок {nextPosition}</span>
            <span className="lesson-title"><span className="course-add-icon" aria-hidden="true">+</span> Добавить урок</span>
          </span>
          <span className="lesson-status">{result.data.length}/{courseLessonLimit}</span>
        </Link>
        : <div className="lesson-row lesson-available course-add-lesson">
          <span>Достигнут лимит уроков</span>
          <span className="lesson-status">{result.data.length}/{courseLessonLimit}</span>
        </div>)}
    </>}
  </section>
}
