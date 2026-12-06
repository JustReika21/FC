import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Link } from 'react-router-dom'
import { errorMessage, post } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import { useResource, useInvalidateResource } from '../courses/useResource'
import { LessonAttempts, LessonSubmissionLog, type Submission, type SubmissionPreview } from './LessonAttempts'
import { LessonCodeEditor } from './LessonCodeEditor'
import type { TestCaseSet } from './lessonTestCases'
import { submissionsPath } from './submissionsPath'
import { useLessonDraft } from './useLessonDraft'
import { useLessonRun } from './useLessonRun'
import { LoadingButtonLabel, LoadingRing } from '../../shared/ui/LoadingRing'

type TaskContent = { content: string; default_code: string | null }

type LessonTaskProps = {
  courseId: string
  lessonId: number
  contentId: number
  request: SessionRequest
  language: 'Python' | 'Java'
  content: string
  starterCode: string | null
  disabled?: boolean
  onTaskSaved?: (content: TaskContent) => void
}

function TestCasePreview({ courseId, lessonId, contentId, request, editing, saving, hasUnsavedChanges }: Pick<LessonTaskProps, 'courseId' | 'lessonId' | 'contentId' | 'request'> & {
  editing?: boolean
  saving?: boolean
  hasUnsavedChanges?: boolean
}) {
  const { result, retry } = useResource<TestCaseSet>(
    `/courses/${courseId}/lessons/${lessonId}/contents/${contentId}/test_cases/preview`, request,
  )

  return <section className="lesson-test-cases">
    <div className="lesson-test-cases-heading">
      <h4>Тест-кейсы</h4>
      {editing && <Link className="glass-button lesson-dialog-button"
        to={`/courses/${courseId}/lessons/${lessonId}/contents/${contentId}/edit`}
        aria-disabled={saving} onClick={event => {
          if (saving) {
            event.preventDefault()
            return
          }
          if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
          if (hasUnsavedChanges && !window.confirm('В задании есть несохранённые изменения. Перейти к тест-кейсам без сохранения?')) {
            event.preventDefault()
          }
        }}>
        Добавить тест-кейсы
      </Link>}
    </div>
    {result.status === 'loading' && <LoadingRing label="Загружаем тест-кейсы" />}
    {result.status === 'error' && <div className="lesson-feedback">
      <p role="alert">Не удалось загрузить тест-кейсы.</p>
      <button className="lesson-dialog-button" type="button" onClick={retry}>Повторить</button>
    </div>}
    {result.status === 'success' && (result.data.test_cases.length === 0 ? <p>Тест-кейсов пока нет.</p> :
      <ol className="plain-list lesson-test-case-list" role="list">{result.data.test_cases.slice(0, 3).map(testCase =>
        <li key={testCase.id}>
          <h5>Тест-кейс {testCase.position}</h5>
          <dl className="lesson-test-case-values">
            <dt>Ввод</dt><dd><pre>{testCase.input}</pre></dd>
            <dt>Ожидаемый вывод</dt><dd><pre>{testCase.output}</pre></dd>
          </dl>
        </li>,
      )}</ol>)}
  </section>
}

function TaskConsolePreview({ description }: { description: string }) {
  const source = useRef<HTMLSpanElement>(null)
  const [lineCount, setLineCount] = useState(0)

  useLayoutEffect(() => {
    const element = source.current
    if (!element || !description) return

    function measure(text: HTMLSpanElement) {
      const lineHeight = parseFloat(getComputedStyle(text).lineHeight)
      const visibleLines = Math.round(text.getBoundingClientRect().height / lineHeight)
      setLineCount(visibleLines || description.split('\n').length)
    }

    measure(element)
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(() => measure(element))
    observer.observe(element)
    return () => observer.disconnect()
  }, [description])

  return <pre className="lesson-workspace-editor lesson-console-code lesson-task-preview" tabIndex={0}>
    <span className="lesson-code-line-numbers" aria-hidden="true">
      {description && Array.from({ length: lineCount }, (_, index) => index + 1).join('\n')}
    </span>
    <span className="lesson-console-source" ref={source}>{description}</span>
  </pre>
}

export function LessonTask({ courseId, lessonId, contentId, request, language, content, starterCode, disabled, onTaskSaved }: LessonTaskProps) {
  const { session } = useAuth()
  const showToast = useToast()
  const invalidate = useInvalidateResource()
  const editing = Boolean(onTaskSaved)
  const userId = !editing && session.status === 'authenticated' ? session.userId : null
  const initialCode = starterCode ?? ''
  const { code, updateCode } = useLessonDraft(userId, lessonId, contentId, initialCode)
  const dialog = useRef<HTMLDialogElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const motion = useRef<Animation | null>(null)
  const attemptButton = useRef<HTMLButtonElement>(null)
  const attemptsToggle = useRef<HTMLButtonElement>(null)
  const backToAttempts = useRef<HTMLButtonElement>(null)
  const [open, setOpen] = useState(false)
  const [editDraft, setEditDraft] = useState<{ content: string; code: string } | null>(null)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const saveInFlight = useRef<AbortController | null>(null)
  const [showAttempts, setShowAttempts] = useState(false)
  const [selected, setSelected] = useState<{ attempt: SubmissionPreview; showCode: boolean } | null>(null)
  const selectedId = selected?.attempt.id ?? null
  const { result: submission, retry: retrySubmission } = useResource<Submission>(
    selectedId === null ? null : `${submissionsPath(courseId, lessonId, contentId)}/${selectedId}`, request,
  )
  const { state: runState, pending, run, retryCheck, attemptsRevision } = useLessonRun(
    courseId, lessonId, contentId, request, open && !editing,
  )
  const id = useId()
  const titleId = `${id}-title`
  const editorId = `${id}-editor`
  const conditionsId = `${id}-conditions`
  const attemptsId = `${id}-attempts`
  const submissionCodeId = `${id}-submission-code`
  const description = content.trim().replace(/\r\n?/g, '\n')
  const changed = editDraft !== null && (editDraft.content !== content || editDraft.code !== initialCode)

  useEffect(() => () => saveInFlight.current?.abort(), [])

  function openTask() {
    if (disabled) return
    if (editing) {
      setEditDraft({ content, code: initialCode })
      setSaveError('')
    }
    setOpen(true)
  }

  async function saveTask() {
    if (!onTaskSaved || !editDraft || !changed || saveInFlight.current) return
    const data: Partial<TaskContent> = {}
    if (editDraft.content !== content) data.content = editDraft.content
    if (editDraft.code !== initialCode) data.default_code = editDraft.code || null

    const controller = new AbortController()
    saveInFlight.current = controller
    setSaving(true)
    setSaveError('')
    try {
      const { content, default_code } = await request<TaskContent>(
        `/courses/${courseId}/lessons/${lessonId}/contents/${contentId}`,
        { ...post(data), method: 'PATCH', signal: controller.signal },
      )
      if (controller.signal.aborted) return
      invalidate(`/courses/${courseId}/lessons/${lessonId}`, request)
      onTaskSaved({ content, default_code })
      setEditDraft({ content, code: default_code ?? '' })
      showToast('Изменения задания сохранены.')
    } catch (cause) {
      if (!controller.signal.aborted) setSaveError(errorMessage(cause))
    } finally {
      saveInFlight.current = null
      if (!controller.signal.aborted) setSaving(false)
    }
  }

  useLayoutEffect(() => {
    if (selectedId !== null) backToAttempts.current?.focus({ preventScroll: true })
    else {
      if (open && attemptButton.current) {
        const target = attemptButton.current.isConnected ? attemptButton.current : attemptsToggle.current
        target?.focus({ preventScroll: true })
      }
      attemptButton.current = null
    }
  }, [open, selectedId])

  const closeTask = useCallback(() => {
    const workspace = dialog.current
    if (saveInFlight.current || !workspace?.open || workspace.hasAttribute('data-closing')) return

    const animation = motion.current
    if (!animation?.currentTime) {
      workspace.close()
      return
    }

    workspace.setAttribute('data-closing', '')
    animation.reverse()
    void animation.finished.then(() => workspace.close(), () => undefined)
  }, [])

  useLayoutEffect(() => {
    const workspace = dialog.current
    const opener = trigger.current
    if (!open || !workspace || !opener) return

    const lesson = opener.closest('main')
    const navbar = document.querySelector('.bar')
    function updateTop() {
      workspace?.style.setProperty('--lesson-navbar-bottom', `${navbar?.getBoundingClientRect().bottom ?? 0}px`)
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape' && !event.defaultPrevented) {
        event.preventDefault()
        closeTask()
      }
    }

    workspace.show()
    updateTop()
    if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      motion.current = workspace.animate([
        { opacity: 0, transform: 'translateY(8px) scale(.99)' },
        { opacity: 1, transform: 'none' },
      ], { duration: 220, easing: 'ease-in-out', fill: 'both' })
    }
    const observer = new ResizeObserver(updateTop)
    if (navbar) observer.observe(navbar)
    if (lesson) lesson.inert = true
    document.addEventListener('keydown', closeOnEscape)

    return () => {
      observer.disconnect()
      document.removeEventListener('keydown', closeOnEscape)
      motion.current?.cancel()
      motion.current = null
      workspace.removeAttribute('data-closing')
      if (lesson) lesson.inert = false
      opener.focus({ preventScroll: true })
    }
  }, [open, closeTask])

  return <section className="glass-card">
    <figure className="lesson-console" aria-label={`Задание на ${language}`} onClick={openTask}>
      <figcaption>
        <span>Задание</span><span>{language}<span aria-hidden="true"> ↗</span></span>
        <button className="lesson-console-trigger" type="button" aria-label={`Открыть задание — ${language}`}
          aria-haspopup="dialog" aria-controls={id} disabled={disabled} ref={trigger} />
      </figcaption>
      <TaskConsolePreview description={description} />
    </figure>

    {open && createPortal(<div className="lesson-task-dismiss-area" aria-hidden="true" onClick={closeTask} />, document.body)}
    {createPortal(<dialog className="lesson-task-dialog" id={id} ref={dialog} aria-labelledby={titleId}
      onClose={() => { setOpen(false); setShowAttempts(false); setSelected(null) }}>
      <header className="lesson-dialog-header">
        <h2 id={titleId}>Задание</h2>
        {editing ? <button className="lesson-run-button" type="button" disabled={!changed || saving} aria-busy={saving}
          onClick={() => void saveTask()}><LoadingButtonLabel pending={saving}>Сохранить</LoadingButtonLabel></button> : <div className="lesson-dialog-actions">
          <button className="lesson-run-button" type="button" aria-label="Запустить" title="Запустить"
            disabled={pending || !code.trim() || selected?.showCode || language !== 'Python'} onClick={() => void run(code)}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">
              <path d="M8 5v14l11-7z" />
            </svg>
          </button>
          <button className="lesson-dialog-button lesson-reset-button" type="button" aria-label="Сбросить код" title="Вернуть начальный код"
            disabled={code === initialCode || selected?.showCode} onClick={() => updateCode(initialCode)}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
              <path d="M3 12a9 9 0 1 1 2.6 6.4M3 5v7h7" />
            </svg>
          </button>
        </div>}
        <button className="lesson-dialog-button" type="button" disabled={saving} onClick={closeTask}>Закрыть</button>
      </header>
      {editing ? editDraft && <>
        {saveError && <p className="form-message lesson-save-error" role="alert">{saveError}</p>}
        <div className="lesson-workspace lesson-workspace-edit">
          <section className="lesson-workspace-pane">
            <label className="lesson-workspace-heading" htmlFor={conditionsId}>Условие</label>
            <div className="lesson-workspace-details">
              <textarea className="field" id={conditionsId} rows={6} value={editDraft.content} disabled={saving}
                onChange={event => setEditDraft({ ...editDraft, content: event.currentTarget.value })} />
              {open && <TestCasePreview courseId={courseId} lessonId={lessonId} contentId={contentId} request={request}
                editing saving={saving} hasUnsavedChanges={changed} />}
            </div>
          </section>
          <section className="lesson-workspace-pane">
            <label className="lesson-workspace-heading" htmlFor={editorId}><span>Стартовый код</span><span>{language}</span></label>
            <LessonCodeEditor id={editorId} language={language} active={open} value={editDraft.code} disabled={saving}
              onChange={code => setEditDraft(draft => draft && { ...draft, code })} />
          </section>
        </div>
      </> : <div className="lesson-workspace">
        <section className="lesson-workspace-pane lesson-workspace-condition">
          {selected ? <header className="lesson-workspace-heading lesson-workspace-switch lesson-submission-heading">
            <button type="button" ref={backToAttempts} onClick={() => setSelected(null)}>← К попыткам</button>
            <h3>Попытка №{selected.attempt.attempt}</h3>
          </header> : <div className="lesson-workspace-heading lesson-workspace-switch" role="group" aria-label="Раздел задания">
            <button type="button" aria-pressed={!showAttempts} aria-controls={conditionsId} onClick={() => setShowAttempts(false)}>Условие</button>
            <button type="button" ref={attemptsToggle} aria-pressed={showAttempts} aria-controls={attemptsId} onClick={() => setShowAttempts(true)}>Попытки</button>
          </div>}
          <div className="lesson-workspace-details" id={conditionsId} tabIndex={0} hidden={showAttempts}>
            <p className="lesson-workspace-description">{description || 'Условие пока не добавлено.'}</p>
            {open && <TestCasePreview courseId={courseId} lessonId={lessonId} contentId={contentId} request={request} />}
          </div>
          <div className="lesson-workspace-details" id={attemptsId} tabIndex={0} hidden={!showAttempts || selected !== null}>
            {open && showAttempts && <LessonAttempts key={attemptsRevision} courseId={courseId} lessonId={lessonId} contentId={contentId} request={request} onSelect={(attempt, button) => {
              attemptButton.current = button
              setSelected({ attempt, showCode: true })
            }} />}
          </div>
          {selected && <div className="lesson-workspace-details" tabIndex={0}>
            {submission.status === 'loading' && <LoadingRing label="Загружаем попытку" />}
            {submission.status === 'error' && <div className="lesson-feedback">
              <p role="alert">Не удалось загрузить попытку.</p>
              <button className="lesson-dialog-button" type="button" onClick={retrySubmission}>Повторить</button>
            </div>}
            {submission.status === 'success' && <LessonSubmissionLog submission={submission.data} />}
          </div>}
        </section>
        <section className="lesson-workspace-pane">
          {selected ? <div className="lesson-workspace-heading lesson-workspace-switch lesson-submission-heading">
            <div className="lesson-code-switch" role="group" aria-label="Вкладки кода">
              <button type="button" aria-pressed={!selected.showCode} aria-controls={editorId}
                onClick={() => setSelected({ ...selected, showCode: false })}>Код</button>
              <button type="button" aria-pressed={selected.showCode} aria-controls={submissionCodeId}
                onClick={() => setSelected({ ...selected, showCode: true })}>Попытка №{selected.attempt.attempt}</button>
            </div>
            <span>{language}</span>
          </div> : <label className="lesson-workspace-heading" htmlFor={editorId}><span>Код</span><span>{language}</span></label>}
          <LessonCodeEditor id={editorId} language={language} active={open} value={code} onChange={updateCode} hidden={selected?.showCode} />
          {selected && <pre className="lesson-workspace-editor lesson-submission-code" id={submissionCodeId} hidden={!selected.showCode}
            tabIndex={0} aria-label={`Код попытки №${selected.attempt.attempt}`}><code>{submission.status === 'success' ? submission.data.code : ''}</code></pre>}
        </section>
        <section className="lesson-workspace-pane">
          <h3 className="lesson-workspace-heading">Результат проверки</h3>
          {runState.status === 'idle' && <p className="lesson-workspace-result">
            {language === 'Python' ? 'Результатов пока нет.' : 'Запуск Java пока недоступен.'}
          </p>}
          {pending && <LoadingRing className="lesson-workspace-result"
            label={runState.status === 'sending' ? 'Отправляем решение' : 'Проверяем решение'} />}
          {(runState.status === 'send-error' || runState.status === 'check-error') && <div className="lesson-workspace-details">
            <div className="lesson-feedback">
              <p role="alert">{runState.message}</p>
              {runState.status === 'check-error' && <button className="lesson-dialog-button" type="button" onClick={retryCheck}>Повторить</button>}
            </div>
          </div>}
          {runState.status === 'complete' && <div className="lesson-workspace-details" tabIndex={0} aria-live="polite">
            <LessonSubmissionLog submission={runState.submission} />
          </div>}
        </section>
      </div>}
    </dialog>, document.body)}
  </section>
}
