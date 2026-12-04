export function submissionsPath(courseId: string, lessonId: number, contentId: number) {
  return `/courses/${courseId}/lessons/${lessonId}/contents/${contentId}/submissions`
}
