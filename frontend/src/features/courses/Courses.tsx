import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { useAuth } from '../auth/AuthProvider'
import { CourseLessons, type LessonPreview } from '../lessons/CourseLessons'
import { useResource } from './useResource'
import defaultCover from './assets/default.jpg'

type CourseSummary = { id: number; title: string; description: string | null }
type CoursePreview = CourseSummary & { cover?: string }
export type Course = CourseSummary & { author_id: number; total_lessons: number }
type Catalog = { courses: CoursePreview[]; page: number; pages: number; total: number }

function Retry({ message, retry }: { message: string; retry: () => void }) {
  return <div className="notice"><p role="alert">{message}</p><button onClick={retry}>Повторить</button></div>
}

export function CatalogPage() {
  const [params] = useSearchParams()
  const page = Number(params.get('page'))
  return <CatalogView key={page} page={Number.isSafeInteger(page) && page >= 1 ? page : 1} />
}

function CatalogView({ page }: { page: number }) {
  const { result, retry } = useResource<Catalog>(`/courses?page=${page}`)
  return <main className="container">
    <h1 className="catalog-heading">Каталог курсов</h1>
    {result.status === 'loading' && <p className="loading" role="status">Загружаем курсы…</p>}
    {result.status === 'error' && <Retry message="Не удалось загрузить каталог." retry={retry} />}
    {result.status === 'success' && <>
      <div className="catalog-list">{result.data.courses.map(course =>
        <Link className="course-card glass-button" to={`/courses/${course.id}`} key={course.id}>
          <img
            className="course-cover"
            src={course.cover || defaultCover}
            alt=""
            width="720"
            height="480"
            onError={({ currentTarget: image }) => {
              if (image.getAttribute('src') !== defaultCover) image.src = defaultCover
            }}
          />
          <div className="course-summary">
            <h2 className="line-clamp-2">{course.title}</h2>
            {course.description && <p className="line-clamp-2">{course.description}</p>}
          </div>
        </Link>)}</div>
      {result.data.courses.length === 0 && <div className="notice"><p>{page === 1 ? 'Курсов пока нет.' : 'На этой странице пока нет курсов.'}</p>
        {page > 1 && <Link className="glass-button" to="/">К началу каталога</Link>}</div>}
      {result.data.pages >= 1 && page <= result.data.pages && <nav aria-label="Страницы каталога" className="pagination">
        {page > 1 && <Link className="glass-button" to={`/?page=${page - 1}`}>← Назад</Link>}
        <span aria-current="page">Страница {page} из {result.data.pages}</span>
        {page < result.data.pages && <Link className="glass-button" to={`/?page=${page + 1}`}>Далее →</Link>}
      </nav>}
    </>}
  </main>
}

export function CoursePage() {
  const { courseId = '' } = useParams()
  if (!/^\d+$/.test(courseId)) return <MissingCourse />
  return <CourseView key={courseId} id={courseId} />
}

function MissingCourse() {
  return <main className="container"><section className="missing">
    <h1>Курс не найден</h1><Link className="glass-button back" to="/">← К каталогу</Link>
  </section></main>
}

function CourseView({ id }: { id: string }) {
  const { session } = useAuth()
  const course = useResource<Course>(`/courses/${id}`)
  const lessons = useResource<LessonPreview[]>(`/courses/${id}/lessons`)
  if (course.result.status === 'error' && course.result.error instanceof ApiError && course.result.error.status === 404) return <MissingCourse />
  return <main className="container"><article className="course-panel">
    <Link className="glass-button back" to="/">← К каталогу</Link>
    {course.result.status === 'loading' && <p className="loading" role="status">Загружаем курс…</p>}
    {course.result.status === 'error' && <Retry message="Не удалось загрузить курс." retry={course.retry} />}
    {course.result.status === 'success' && <>
      <header className="glass-card course-intro">
        <div className="course-intro-heading">
          <h1>{course.result.data.title}</h1>
          {session.status === 'authenticated' && session.userId === course.result.data.author_id &&
            <Link className="glass-button course-edit-link" to={`/courses/${id}/edit/`}>
              <span aria-hidden="true">🖌</span> Редактировать
            </Link>}
        </div>
        {course.result.data.description && <p>{course.result.data.description}</p>}
      </header>
      <section className="glass-card lesson-section" aria-labelledby="lesson-heading">
        <h2 id="lesson-heading">Уроки курса</h2>
        {lessons.result.status === 'loading' && <p className="loading" role="status">Загружаем уроки…</p>}
        {lessons.result.status === 'error' && <Retry message="Не удалось загрузить уроки." retry={lessons.retry} />}
        {lessons.result.status === 'success' && (lessons.result.data.length
          ? <CourseLessons courseId={id} lessons={lessons.result.data} />
          : <p>В этом курсе пока нет уроков.</p>)}
      </section>
    </>}
  </article></main>
}
