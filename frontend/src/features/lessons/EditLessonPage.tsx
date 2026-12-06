import { Fragment } from 'react'
import { useParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import type { SessionRequest } from '../auth/AuthProvider'
import { OwnedCoursePage } from '../courses/OwnedCoursePage'
import { useResource } from '../courses/useResource'
import { LessonContentEditor } from './LessonContentEditor'
import type { Lesson } from './LessonMarkdown'
import { LessonCopyEditor } from './LessonCopyEditor'
import { LoadingRing } from '../../shared/ui/LoadingRing'

export function EditLessonPage() {
  const { lessonId = '' } = useParams()
  return <OwnedCoursePage mode="edit-lesson">{(course, courseId, request) =>
    /^\d+$/.test(lessonId)
      ? <LessonEditor key={`${course.author_id}/${courseId}/${lessonId}`}
        courseId={courseId} lessonId={lessonId} request={request} />
      : <h1>Урок не найден</h1>
  }</OwnedCoursePage>
}

function LessonEditor({ courseId, lessonId, request }: { courseId: string; lessonId: string; request: SessionRequest }) {
  const path = `/courses/${courseId}/lessons/${lessonId}`
  const { result, refreshing, retry } = useResource<Lesson>(path, request)
  if (result.status === 'loading') return <LoadingRing label="Загружаем урок" size="page" />
  if (result.status === 'error') {
    if (result.error instanceof ApiError) {
      if (result.error.status === 403) return <h1>Редактирование урока недоступно</h1>
      if (result.error.status === 404) return <h1>Урок не найден</h1>
    }
    return <div className="lesson-feedback">
      <p role="alert">Не удалось загрузить урок.</p><button onClick={retry}>Повторить</button>
    </div>
  }

  const lesson = result.data
  return <Fragment key={refreshing ? 'cached' : 'fresh'}>
    <header className="glass-card lesson-header">
      <p className="lesson-number">Урок {lesson.position}</p>
      <LessonCopyEditor field="title" initialValue={lesson.title} path={path} request={request} disabled={refreshing} />
    </header>
    <LessonContentEditor initialBlocks={lesson.contents} path={path} courseId={courseId} lessonId={lesson.id} request={request}
      disabled={refreshing} />
  </Fragment>
}
