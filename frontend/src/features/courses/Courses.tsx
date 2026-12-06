import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { Pagination } from '../../shared/ui/Pagination'
import { useAuth } from '../auth/AuthProvider'
import type { LessonPreview } from '../lessons/CourseLessons'
import { CourseDescription } from './CourseDescription'
import { CourseLessonSection } from './CourseLessonSection'
import { hyphenateCourseText } from './hyphenateCourseText'
import { useCourseEnrollment } from './useCourseEnrollment'
import { useResource } from './useResource'
import defaultCover from './assets/default.jpg'
import { LoadingButtonLabel, LoadingRing } from '../../shared/ui/LoadingRing'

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
    {result.status === 'loading' && <LoadingRing label="Загружаем курсы" size="page" />}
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
        {page > 1 && <Link className="glass-button" to="/courses">К началу каталога</Link>}</div>}
      <Pagination page={page} pages={result.data.pages} label="Страницы каталога" />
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
    <h1>Курс не найден</h1><Link className="glass-button back" to="/courses">← К каталогу</Link>
  </section></main>
}

function CourseView({ id }: { id: string }) {
  const { session } = useAuth()
  const course = useResource<Course>(`/courses/${id}`)
  const lessons = useResource<LessonPreview[]>(`/courses/${id}/lessons`)
  if (course.result.status === 'error' && course.result.error instanceof ApiError && course.result.error.status === 404) return <MissingCourse />
  const loading = course.result.status === 'loading' || (course.result.status === 'success' && session.status === 'loading')
  return <main className="container"><article className="course-panel">
    <Link className="glass-button back" to="/courses">← К каталогу</Link>
    {loading && <LoadingRing label="Загружаем курс" size="page" />}
    {course.result.status === 'error' && <Retry message="Не удалось загрузить курс." retry={course.retry} />}
    {!loading && course.result.status === 'success' && <CourseDetails
      key={session.status === 'authenticated' ? session.userId : session.status}
      id={id} course={course.result.data} lessons={lessons} />}
  </article></main>
}

function CourseDetails({ id, course, lessons }: {
  id: string
  course: Course
  lessons: ReturnType<typeof useResource<LessonPreview[]>>
}) {
  const { session } = useAuth()
  const authenticated = session.status === 'authenticated' ? session : null
  const enrollment = useCourseEnrollment(id, authenticated ?? undefined)
  const access = session.status === 'guest' || enrollment.completed !== undefined ? 'ready'
    : session.status === 'error' || enrollment.status === 'error' ? 'error' : 'loading'

  return <>
    <header className="glass-card course-intro">
      {authenticated && <div className="course-intro-actions">
        {access === 'loading' && <LoadingRing className="course-enrollment-action" label="Проверяем запись" size="inline" />}
        {enrollment.status === 'error' && <>
          <span role="alert">Не удалось проверить доступ к урокам.</span>
          <button type="button" onClick={enrollment.retry}>Повторить</button>
        </>}
        {enrollment.completed === null && <button className="course-enrollment-action" type="button" disabled={enrollment.pending || enrollment.refreshing}
          aria-busy={enrollment.pending} onClick={enrollment.enroll}>
          <LoadingButtonLabel pending={enrollment.pending}>Записаться</LoadingButtonLabel>
        </button>}
        {typeof enrollment.completed === 'number' && <span className="course-enrollment-action course-enrollment-status" role="status">Вы записаны</span>}
        {enrollment.error && <span role="alert">{enrollment.error}</span>}
        {authenticated.userId === course.author_id && <Link className="glass-button course-edit-link" to={`/courses/${id}/edit`}>
          <span aria-hidden="true">✎</span> Редактировать
        </Link>}
      </div>}
      <h1>{hyphenateCourseText(course.title)}</h1>
      {course.description && <CourseDescription value={course.description} />}
    </header>
    <CourseLessonSection courseId={id} lessons={lessons} completed={enrollment.completed} access={access} />
  </>
}
