import { Navigate, useLocation } from 'react-router-dom'
import type { SessionRequest } from '../auth/AuthProvider'
import type { LessonPreview } from '../lessons/CourseLessons'
import { CourseCopyEditor } from './CourseCopyEditor'
import { CourseLessonSection } from './CourseLessonSection'
import type { Course } from './Courses'
import { OwnedCoursePage } from './OwnedCoursePage'
import { useResource } from './useResource'

export function EditCoursePage() {
  const { pathname, search, hash } = useLocation()
  if (pathname.endsWith('/')) {
    return <Navigate to={{ pathname: pathname.replace(/\/+$/, ''), search, hash }} replace />
  }

  return <OwnedCoursePage>{(course, courseId, request, refreshing) =>
    <CourseEditor key={courseId} course={course} courseId={courseId} request={request} refreshing={refreshing} />
  }</OwnedCoursePage>
}

function CourseEditor({ course, courseId, request, refreshing }: {
  course: Course; courseId: string; request: SessionRequest; refreshing: boolean
}) {
  const lessons = useResource<LessonPreview[]>(`/courses/${courseId}/lessons`)
  return <>
    <CourseCopyEditor course={course} courseId={courseId} request={request} refreshing={refreshing} />
    <CourseLessonSection courseId={courseId} lessons={lessons} editable />
  </>
}
