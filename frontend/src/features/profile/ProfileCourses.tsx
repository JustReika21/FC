import { Link } from 'react-router-dom'
import defaultCover from '../courses/assets/default.jpg'
import { useResource } from '../courses/useResource'

type EnrolledCourse = {
  id: number
  title: string
  description: string | null
  cover_url?: string
  completed_lessons: number
  total_lessons: number
}

function EnrolledCourseCard({ course }: { course: EnrolledCourse }) {
  const total = Math.max(0, course.total_lessons)
  const completed = Math.min(total, Math.max(0, course.completed_lessons))
  const progress = total ? Math.round(completed / total * 100) : 0

  return <article className="glass-card profile-course">
    <img
      className="profile-course-cover"
      src={course.cover_url || `/api/v1/courses/${course.id}/cover`}
      alt=""
      width="720"
      height="480"
      loading="lazy"
      onError={({ currentTarget }) => {
        if (currentTarget.getAttribute('src') !== defaultCover) currentTarget.src = defaultCover
      }}
    />
    <div className="profile-course-details">
      <h3><Link to={`/courses/${course.id}`}>{course.title}</Link></h3>
      {course.description && <p className="profile-course-description">{course.description}</p>}
      <div className="profile-course-stats">
        <span>{total ? `Пройдено уроков: ${completed} из ${total}` : 'Уроков пока нет'}</span>
        <strong>{progress}%</strong>
      </div>
      <progress aria-label={`Прогресс курса «${course.title}»`} value={completed} max={total || 1} />
    </div>
  </article>
}

export function ProfileCourses({ userId, ownProfile }: { userId: string; ownProfile: boolean }) {
  const { result, retry } = useResource<EnrolledCourse[]>(`/enrollments/${userId}`)

  return <section className="profile-courses" aria-labelledby="profile-courses-title">
    <h2 id="profile-courses-title">{ownProfile ? 'Мои курсы' : 'Курсы пользователя'}</h2>
    {result.status === 'loading' && <p className="loading" role="status">Загружаем курсы…</p>}
    {result.status === 'error' && <div className="glass-card profile-card notice">
      <p role="alert">Не удалось загрузить курсы.</p>
      <button onClick={retry}>Повторить</button>
    </div>}
    {result.status === 'success' && (result.data.length > 0
      ? <ul className="profile-courses-list" role="list">
        {result.data.map(course => <li key={course.id}><EnrolledCourseCard course={course} /></li>)}
      </ul>
      : <div className="glass-card profile-card notice">
        <p>{ownProfile ? 'Вы пока не записаны ни на один курс.' : 'У пользователя пока нет курсов.'}</p>
        {ownProfile && <Link className="glass-button" to="/">К каталогу курсов</Link>}
      </div>)}
  </section>
}
