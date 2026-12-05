import type { SessionRequest } from '../auth/AuthProvider'
import type { LessonPreview } from '../lessons/CourseLessons'
import { CourseCopyEditor } from './CourseCopyEditor'
import { CourseLessonSection } from './CourseLessonSection'
import type { Course } from './Courses'
import { OwnedCoursePage } from './OwnedCoursePage'
import { useResource } from './useResource'

export function EditCoursePage() {
  return <OwnedCoursePage>{(course, courseId, request) =>
    <CourseEditor key={courseId} course={course} courseId={courseId} request={request} />
  }</OwnedCoursePage>
}

function CourseEditor({ course, courseId, request }: { course: Course; courseId: string; request: SessionRequest }) {
  const lessons = useResource<LessonPreview[]>(`/courses/${courseId}/lessons`)
  return <>
    <CourseCopyEditor course={course} courseId={courseId} request={request} />
    <CourseLessonSection courseId={courseId} lessons={lessons} editable />
  </>
}
