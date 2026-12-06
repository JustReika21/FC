import { useCallback, useEffect, useId, useRef, useState, type ChangeEvent, type FormEvent } from 'react'
import { errorMessage } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import type { SessionRequest } from '../auth/AuthProvider'
import { EditTextTrigger } from '../courses/EditTextTrigger'
import { LessonMarkdown } from './LessonMarkdown'
import { lessonContentLengthLimit, lessonTitleLimit } from './lessonLimits'
import { LoadingButtonLabel } from '../../shared/ui/LoadingRing'
import { useInvalidateResource } from '../courses/useResource'

export function LessonCopyEditor({ field, initialValue, path, request, disabled }: {
  field: 'title' | 'content'
  initialValue: string
  path: string
  request: SessionRequest
  disabled?: boolean
}) {
  const showToast = useToast()
  const invalidate = useInvalidateResource()
  const [saved, setSaved] = useState(initialValue)
  const [draft, setDraft] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const fieldId = useId()
  const restoreFocus = useRef(false)
  const inFlight = useRef<AbortController | null>(null)
  useEffect(() => () => inFlight.current?.abort(), [])

  const focusEditTrigger = useCallback((button: HTMLButtonElement | null) => {
    if (!button || !restoreFocus.current) return
    restoreFocus.current = false
    button.focus()
  }, [])

  const isTitle = field === 'title'
  const limit = isTitle ? lessonTitleLimit : lessonContentLengthLimit
  const value = isTitle ? draft?.trim() ?? '' : draft ?? ''
  const length = Array.from(value).length
  const changed = value !== saved
  const invalid = !value.trim() || length > limit

  function close() {
    restoreFocus.current = true
    setDraft(null)
    setError('')
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!changed || invalid || inFlight.current) return
    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      const updated = await request<Record<typeof field, string>>(path, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ [field]: value }),
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      const lessonPath = path.split('/contents/')[0]
      invalidate(lessonPath, request)
      if (isTitle) invalidate(lessonPath.slice(0, lessonPath.lastIndexOf('/')))
      setSaved(updated[field])
      showToast(isTitle ? 'Название урока сохранено.' : 'Текстовый блок сохранён.')
      close()
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  if (draft === null) {
    const onEdit = () => setDraft(saved)
    return isTitle
      ? <EditTextTrigger heading value={saved} onEdit={onEdit} buttonRef={focusEditTrigger} disabled={disabled} />
      : <div className="lesson-prose lesson-prose-editable">
        {saved.trim() ? <LessonMarkdown text={saved} editing={{ onEdit, disabled }} /> : <p>Текстовый блок пуст.</p>}
        <EditTextTrigger overlay value="Редактировать текстовый блок" onEdit={onEdit} buttonRef={focusEditTrigger} disabled={disabled} />
      </div>
  }

  const input = {
    id: fieldId,
    value: draft,
    disabled: pending,
    autoFocus: true,
    'aria-invalid': invalid,
    'aria-describedby': `${fieldId}-count`,
    onChange: (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setDraft(event.currentTarget.value),
  }

  return <form className="course-copy-editor"
    aria-label={isTitle ? 'Редактирование названия урока' : 'Редактирование текстового блока'} onSubmit={save}>
    <div className="course-writing-field">
      <label htmlFor={fieldId}>{isTitle ? 'Название урока' : 'Текст'}</label>
      <div className="course-text-entry">
        {isTitle ? <input {...input} /> : <textarea {...input} rows={5} />}
        <small id={`${fieldId}-count`} className="course-field-count" data-over-limit={length > limit}>
          {length}/{limit}
        </small>
      </div>
      {invalid && <p role="alert">{isTitle
        ? `Название должно содержать от 1 до ${limit} символов.`
        : `Введите текст длиной до ${limit} символов.`}</p>}
    </div>
    {error && <p className="form-message" role="alert">{error}</p>}
    <div className="course-edit-actions">
      {changed && <button type="submit" disabled={pending || invalid} aria-busy={pending}>
        <LoadingButtonLabel pending={pending}>Сохранить</LoadingButtonLabel>
      </button>}
      <button type="button" disabled={pending} onClick={close}>Отмена</button>
    </div>
  </form>
}
