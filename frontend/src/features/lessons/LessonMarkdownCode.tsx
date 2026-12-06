import { useId, type KeyboardEvent, type MouseEvent } from 'react'
import { useToast } from '../../shared/toast/useToast'
import { highlightPython, LessonConsoleLines } from './lessonCode'

export type LessonMarkdownEdit = { onEdit: () => void; disabled?: boolean }

export function LessonMarkdownCode({ code, inline = false, language, editing }: {
  code: string
  inline?: boolean
  language?: string
  editing?: LessonMarkdownEdit
}) {
  const showToast = useToast()
  const codeId = useId()
  const python = !language || /^(python|py|python3)$/i.test(language)

  async function copy() {
    try {
      await navigator.clipboard.writeText(code)
      showToast('Код скопирован в буфер обмена.')
    } catch {
      showToast('Не удалось скопировать код.')
    }
  }

  function activate() {
    if (editing) {
      if (!editing.disabled) editing.onEdit()
    } else {
      void copy()
    }
  }

  function handleClick(event: MouseEvent<HTMLElement>) {
    event.preventDefault()
    activate()
  }

  function handleKeyDown(event: KeyboardEvent<HTMLElement>) {
    if (event.key !== 'Enter' && event.key !== ' ') return
    event.preventDefault()
    if (!event.repeat) activate()
  }

  const control = {
    className: 'lesson-workspace-editor lesson-console-code',
    role: 'button',
    tabIndex: editing?.disabled ? -1 : 0,
    'aria-label': editing ? 'Изменить текстовый блок' : 'Скопировать код',
    'aria-disabled': editing?.disabled,
    'aria-describedby': codeId,
    title: editing ? undefined : 'Скопировать код',
    onKeyDown: handleKeyDown,
  }
  const source = <code className="lesson-console-source lesson-syntax" id={codeId}>
    {inline ? (python ? highlightPython(code) : code) : <LessonConsoleLines code={code} python={python} />}
  </code>
  const editClass = editing ? ' lesson-console-editable' : ''
  const editHint = editing && <span className="course-edit-hint" aria-hidden="true">Изменить</span>

  if (inline) return <span className={`lesson-console lesson-console-inline${editClass}`}>
    <span {...control} onClick={handleClick}>{source}</span>
    {editHint}
  </span>

  return <figure className={`lesson-console lesson-console-snippet${editClass}`} onClick={handleClick}>
    <figcaption>
      <span>Пример кода</span>
      <span>{python ? 'Python' : language}<span aria-hidden="true"
        title={editing ? undefined : 'Скопировать код'}>{editing ? ' ✎' : ' ⧉'}</span></span>
    </figcaption>
    <pre {...control}>{source}</pre>
    {editHint}
  </figure>
}
