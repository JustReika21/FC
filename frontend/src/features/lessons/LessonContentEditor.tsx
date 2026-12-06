import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { errorMessage, post } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import type { SessionRequest } from '../auth/AuthProvider'
import { LessonCopyEditor } from './LessonCopyEditor'
import type { LessonContent } from './LessonMarkdown'
import { LessonTask } from './LessonTask'
import { lessonContentLengthLimit, lessonContentPositionLimit } from './lessonLimits'
import { LoadingButtonLabel } from '../../shared/ui/LoadingRing'
import { useInvalidateResource } from '../courses/useResource'

const contentTypeOptions = [
  { value: 'text', label: 'Текст' },
  { value: 'python', label: 'Задание на Python' },
] as const

type Draft = { type: (typeof contentTypeOptions)[number]['value']; content: string; defaultCode: string }

export function LessonContentEditor({ initialBlocks, path, courseId, lessonId, request, disabled }: {
  initialBlocks: LessonContent[]
  path: string
  courseId: string
  lessonId: number
  request: SessionRequest
  disabled?: boolean
}) {
  const showToast = useToast()
  const invalidate = useInvalidateResource()
  const [blocks, setBlocks] = useState(initialBlocks)
  const [draft, setDraft] = useState<Draft | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const restoreFocus = useRef(false)
  const inFlight = useRef<AbortController | null>(null)
  const sortedBlocks = [...blocks].sort((a, b) => a.position - b.position)
  const contentLength = Array.from(draft?.content ?? '').length
  const codeLength = Array.from(draft?.defaultCode ?? '').length
  const contentOverLimit = contentLength > lessonContentLengthLimit
  const codeOverLimit = draft?.type === 'python' && codeLength > lessonContentLengthLimit
  const canSave = Boolean(draft?.content.trim()) && !contentOverLimit && !codeOverLimit
  useEffect(() => () => inFlight.current?.abort(), [])

  const focusAddButton = useCallback((button: HTMLButtonElement | null) => {
    if (!button || !restoreFocus.current) return
    restoreFocus.current = false
    button.focus()
  }, [])

  function closeForm() {
    restoreFocus.current = true
    setDraft(null)
    setError('')
  }

  function openForm() {
    setDraft({ type: 'text', content: '', defaultCode: '' })
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!draft || !canSave || inFlight.current) return

    const data = {
      type: draft.type,
      content: draft.content,
      default_code: draft.type === 'python' && draft.defaultCode !== '' ? draft.defaultCode : null,
    }
    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      const { id } = await request<{ id: number }>(`${path}/contents`, {
        // Сервис ограничивает позицию номером последнего блока плюс один.
        ...post({ ...data, position: lessonContentPositionLimit }),
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      invalidate(path, request)
      const position = Math.min(lessonContentPositionLimit, (sortedBlocks.at(-1)?.position ?? 0) + 1)
      setBlocks(current => [...current, { id, ...data, position }])
      showToast('Блок добавлен.')
      closeForm()
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <section className="lesson-body" aria-label="Материалы урока">
    {sortedBlocks.length === 0 && <p className="lesson-empty">В этом уроке пока нет материалов.</p>}
    {sortedBlocks.map(block => block.type === 'text'
      ? <div key={block.id} className="glass-card">
        <LessonCopyEditor field="content" initialValue={block.content} path={`${path}/contents/${block.id}`} request={request}
          disabled={disabled} />
      </div>
      : <LessonTask key={block.id} courseId={courseId} lessonId={lessonId} contentId={block.id} request={request}
        language={block.type === 'python' ? 'Python' : 'Java'} content={block.content} starterCode={block.default_code} disabled={disabled}
        onTaskSaved={saved => setBlocks(current => current.map(item => item.id === block.id ? { ...item, ...saved } : item))} />)}
    {draft
      ? <form className="glass-card lesson-content-form" aria-label="Создание контента" onSubmit={save}>
        <div className="lesson-content-fields">
          <fieldset className="lesson-content-type" disabled={pending}>
            <legend>Тип контента</legend>
            <div className="lesson-content-options">
              {contentTypeOptions.map(({ value, label }) => <label key={value}>
                <input className="visually-hidden" type="radio" name="content-type" value={value}
                  checked={draft.type === value} autoFocus={value === 'text'}
                  onChange={() => setDraft({ ...draft, type: value })} />
                <span>{label}</span>
              </label>)}
            </div>
          </fieldset>
          <div className="course-writing-field">
            <label htmlFor="lesson-content-text">{draft.type === 'python' ? 'Условие задачи' : 'Текст'}</label>
            <div className="course-text-entry">
              <textarea id="lesson-content-text" rows={5} value={draft.content} required disabled={pending}
                aria-describedby="lesson-content-text-count" aria-invalid={contentOverLimit}
                onChange={event => setDraft({ ...draft, content: event.currentTarget.value })} />
              <small id="lesson-content-text-count" className="course-field-count" data-over-limit={contentOverLimit}>
                {contentLength}/{lessonContentLengthLimit}
              </small>
            </div>
          </div>
          {draft.type === 'python' && <div className="course-writing-field">
            <label htmlFor="lesson-content-default-code">Стартовый код</label>
            <div className="course-text-entry">
              <textarea id="lesson-content-default-code" rows={6} value={draft.defaultCode} spellCheck={false}
                autoCapitalize="off" disabled={pending}
                aria-describedby="lesson-content-code-count" aria-invalid={codeOverLimit}
                onChange={event => setDraft({ ...draft, defaultCode: event.currentTarget.value })} />
              <small id="lesson-content-code-count" className="course-field-count" data-over-limit={codeOverLimit}>
                {codeLength}/{lessonContentLengthLimit}
              </small>
            </div>
          </div>}
        </div>
        {error && <p className="form-message" role="alert">{error}</p>}
        <div className="lesson-content-actions">
          <button type="submit" disabled={pending || !canSave} aria-busy={pending}>
            <LoadingButtonLabel pending={pending}>Сохранить</LoadingButtonLabel>
          </button>
          <button type="button" disabled={pending} onClick={closeForm}>Отмена</button>
        </div>
      </form>
      : <button className="glass-button lesson-content-add" type="button" ref={focusAddButton}
        aria-label="Добавить контент" disabled={disabled} onClick={openForm}>
        <span className="lesson-content-plus" aria-hidden="true" />
      </button>}
  </section>
}
