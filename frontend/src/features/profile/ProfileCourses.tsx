import { Link, useSearchParams } from 'react-router-dom'
import { addSoftHyphens } from '../../shared/text/addSoftHyphens'
import defaultCover from '../courses/assets/default.jpg'
import { useResource } from '../courses/useResource'
import { LoadingRing } from '../../shared/ui/LoadingRing'

type EnrolledCourse = {
  id: number
  title: string
  cover: string
  lessons_completed: number
  total_lessons: number
}

type PaginatedUserEnrollments = {
  courses: EnrolledCourse[]
  total: number
  page: number
  limit: number
  pages: number
}

function EnrolledCourseCard({ course }: { course: EnrolledCourse }) {
  const total = Math.max(0, course.total_lessons)
  const completed = Math.min(total, Math.max(0, course.lessons_completed))
  const progress = total ? completed / total * 100 : 0

  return <Link className="glass-card profile-course" to={`/courses/${course.id}`} aria-label={course.title}>
    <img
      className="profile-course-cover"
      src={course.cover || defaultCover}
      alt=""
      width="720"
      height="480"
      loading="lazy"
      onError={({ currentTarget }) => {
        if (currentTarget.getAttribute('src') !== defaultCover) currentTarget.src = defaultCover
      }}
    />
    <div className="profile-course-details">
      <h3 className="line-clamp-2">{addSoftHyphens(course.title)}</h3>
      <div
        className="profile-course-progress"
        role="progressbar"
        aria-label={`Прогресс курса «${course.title}»`}
        aria-valuenow={completed}
        aria-valuemax={total || 1}
        aria-valuetext={`${completed} из ${total}`}
      >
        <span className="profile-course-progress-fill" style={{ width: `${progress}%` }} aria-hidden="true" />
        <span className="profile-course-progress-label">{completed}/{total}</span>
      </div>
    </div>
  </Link>
}

export function ProfileCourses({ userId, ownProfile }: { userId: string; ownProfile: boolean }) {
  const [params] = useSearchParams()
  const requestedPage = Number(params.get('page'))
  const page = Number.isSafeInteger(requestedPage) && requestedPage >= 1 ? requestedPage : 1
  const { result, retry } = useResource<PaginatedUserEnrollments>(`/enrollments/${userId}?page=${page}`)

  return <section className="profile-courses" aria-labelledby="profile-courses-title">
    <h2 id="profile-courses-title" className="visually-hidden">Курсы пользователя</h2>
    {result.status === 'loading' && <LoadingRing label="Загружаем курсы" />}
    {result.status === 'error' && <div className="glass-card profile-card notice">
      <p role="alert">Не удалось загрузить курсы.</p>
      <button onClick={retry}>Повторить</button>
    </div>}
    {result.status === 'success' && <>
      {result.data.courses.length > 0 && <ul className="plain-list profile-courses-list" role="list">
        {result.data.courses.map(course => <li key={course.id}><EnrolledCourseCard course={course} /></li>)}
      </ul>}
      {result.data.total === 0 && <div className="glass-card profile-card notice">
        <p>{ownProfile ? 'Вы пока не записаны ни на один курс.' : 'У пользователя пока нет курсов.'}</p>
        {ownProfile && <Link className="glass-button" to="/courses">К каталогу курсов</Link>}
      </div>}
      {result.data.total > 0 && page > result.data.pages && <div className="glass-card profile-card notice">
        <p>На этой странице пока нет курсов.</p>
        <Link className="glass-button" to="?page=1">К первой странице</Link>
      </div>}
      {result.data.pages > 1 && page <= result.data.pages && <nav className="pagination" aria-label="Страницы курсов пользователя">
        {page > 1 && <Link className="glass-button" to={`?page=${page - 1}`}>← Назад</Link>}
        <span aria-current="page">Страница {page} из {result.data.pages}</span>
        {page < result.data.pages && <Link className="glass-button" to={`?page=${page + 1}`}>Далее →</Link>}
      </nav>}
    </>}
  </section>
}
