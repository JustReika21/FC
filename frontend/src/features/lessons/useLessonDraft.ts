import { useState } from 'react'

export function useLessonDraft(userId: number | null, lessonId: number, contentId: number, starterCode: string) {
  const key = userId === null ? null : `fc:lesson-draft:${userId}:${lessonId}:${contentId}`
  const [code, setCode] = useState(() => {
    try {
      return key ? window.localStorage.getItem(key) ?? starterCode : starterCode
    } catch {
      return starterCode
    }
  })

  function updateCode(value: string) {
    setCode(value)
    if (key === null) return

    try {
      if (value === starterCode) window.localStorage.removeItem(key)
      else window.localStorage.setItem(key, value)
    } catch {
      // Если хранилище недоступно, черновик остаётся в редакторе.
    }
  }

  return { code, updateCode }
}
