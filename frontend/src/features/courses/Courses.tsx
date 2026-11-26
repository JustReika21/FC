import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { useResource } from './useResource'
import cover from './assets/cover.png'

type Course = { id: number; title: string; description: string | null }
type Catalog = { courses: Course[]; page: number; pages: number; total: number }
type Lesson = { id: number; title: string; position: number }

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
    <header className="page-heading"><h1>Каталог курсов</h1>
      {result.status === 'success' && <span>Всего курсов · {result.data.total}</span>}
    </header>
    {result.status === 'loading' && <p role="status">Загружаем курсы…</p>}
    {result.status === 'error' && <Retry message="Не удалось загрузить каталог." retry={retry} />}
    {result.status === 'success' && <>
      <div className="grid">{result.data.courses.map(course =>
        <Link className="card" to={`/courses/${course.id}`} key={course.id}>
          <img src={cover} alt="" width="800" height="360" />
          <div className="card-body"><h2>{course.title}</h2>{course.description && <p>{course.description}</p>}
            <span className="open-course">Открыть курс <span aria-hidden="true">↗</span></span>
          </div>
        </Link>)}</div>
      {result.data.courses.length === 0 && <div className="notice"><p>{page === 1 ? 'Курсов пока нет.' : 'На этой странице пока нет курсов.'}</p>
        {page > 1 && <Link to="/">К началу каталога</Link>}</div>}
      {result.data.pages > 1 && page <= result.data.pages && <nav aria-label="Страницы каталога" className="pagination">
        {page > 1 && <Link to={`/?page=${page - 1}`}>← Назад</Link>}
        <span>Страница {page} из {result.data.pages}</span>
        {page < result.data.pages && <Link to={`/?page=${page + 1}`}>Далее →</Link>}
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
  return <main className="container"><Link className="back" to="/">← К каталогу</Link><h1>Курс не найден</h1></main>
}

function CourseView({ id }: { id: string }) {
  const course = useResource<Course>(`/courses/${id}`)
  const lessons = useResource<Lesson[]>(`/courses/${id}/lessons`)
  if (course.result.status === 'error' && course.result.error instanceof ApiError && course.result.error.status === 404) return <MissingCourse />
  return <main className="container"><Link className="back" to="/">← К каталогу</Link>
    {course.result.status === 'loading' && <p role="status">Загружаем курс…</p>}
    {course.result.status === 'error' && <Retry message="Не удалось загрузить курс." retry={course.retry} />}
    {course.result.status === 'success' && <>
      <header className="course-intro"><div><h1>{course.result.data.title}</h1><p>{course.result.data.description}</p></div>
        <img src={cover} alt="" width="800" height="360" /></header>
      <h2>Уроки курса</h2>
      {lessons.result.status === 'loading' && <p role="status">Загружаем уроки…</p>}
      {lessons.result.status === 'error' && <Retry message="Не удалось загрузить уроки." retry={lessons.retry} />}
      {lessons.result.status === 'success' && (lessons.result.data.length
        ? <ol className="lessons">{[...lessons.result.data].sort((a, b) => a.position - b.position).map(lesson => <li key={lesson.id}>{lesson.title}</li>)}</ol>
        : <p className="notice">В этом курсе пока нет уроков.</p>)}
    </>}
  </main>
}
