import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { ApiError, errorMessage, post } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import type { SessionRequest } from '../auth/AuthProvider'
import { OwnedCoursePage } from '../courses/OwnedCoursePage'
import { useResource } from '../courses/useResource'
import { MAX_TEST_CASE_ARGUMENTS, readTestCases, writeTestCase, type TestCaseSet, type TestCaseVariable } from './lessonTestCases'

type TestCaseDraft = { variables: (TestCaseVariable & { id: number })[]; output: string }

export function EditLessonTestCasesPage() {
  const { lessonId = '', contentId = '' } = useParams()
  return <OwnedCoursePage mode="edit-lesson">{(_, courseId, request) => {
    if (!/^\d+$/.test(lessonId) || !/^\d+$/.test(contentId)) return <h1>Задание не найдено</h1>
    const lessonPath = `/courses/${courseId}/lessons/${lessonId}`
    const path = `${lessonPath}/contents/${contentId}/test_cases`
    return <section className="test-case-editor" aria-label="Тест-кейсы задания">
      <TestCaseList key={path} path={path} request={request} />
    </section>
  }}</OwnedCoursePage>
}

function TestCaseList({ path, request }: { path: string; request: SessionRequest }) {
  const { result, retry } = useResource<TestCaseSet>(path, request)
  if (result.status === 'loading') return <p className="loading" role="status">Загружаем тест-кейсы…</p>
  if (result.status === 'error') {
    if (result.error instanceof ApiError && result.error.status === 404 && result.error.message === 'Тест-кейсы не найдены') {
      return <TestCaseEditor initialCases={[]} path={path} request={request} />
    }
    return <div className="lesson-feedback">
      <p role="alert">{errorMessage(result.error)}</p>
      <button type="button" onClick={retry}>Повторить</button>
    </div>
  }
  return <TestCaseEditor initialCases={result.data.test_cases} path={path} request={request} />
}

function TestCaseEditor({ initialCases, path, request }: {
  initialCases: TestCaseSet['test_cases']
  path: string
  request: SessionRequest
}) {
  const showToast = useToast()
  const [cases, setCases] = useState(initialCases)
  const [draft, setDraft] = useState<TestCaseDraft | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const upload = useRef<HTMLInputElement>(null)
  const nextVariableId = useRef(1)
  const inFlight = useRef<AbortController | null>(null)
  useEffect(() => () => inFlight.current?.abort(), [])

  async function save(source: TestCaseDraft | File) {
    if (inFlight.current) return
    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      const importing = source instanceof File
      const testCases = importing ? await readTestCases(source) : [writeTestCase(source.variables, source.output)]
      if (controller.signal.aborted) return
      const { test_cases } = await request<TestCaseSet>(path, { ...post({ test_cases: testCases }), signal: controller.signal })
      if (controller.signal.aborted) return
      setCases(test_cases)
      showToast(importing ? 'Тест-кейсы импортированы.' : 'Тест-кейс добавлен.')
      if (!importing) setDraft(null)
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof SyntaxError ? cause.message : errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  function changeVariable(id: number, field: keyof TestCaseVariable, value: string) {
    if (!draft) return
    setDraft({ ...draft, variables: draft.variables.map(variable =>
      variable.id === id ? { ...variable, [field]: value } : variable,
    ) })
  }

  return <>
    <div className="course-edit-actions">
      <button type="button" disabled={pending || draft !== null}
        onClick={() => setDraft({ variables: [{ id: 0, name: '', value: '' }], output: '' })}>
        Добавить тест-кейс
      </button>
      <button type="button" disabled={pending} aria-describedby="test-case-json-format"
        onClick={() => upload.current?.click()}>Загрузить JSON</button>
      <input type="file" accept=".json,application/json" aria-label="Файл JSON" hidden ref={upload}
        onChange={event => {
          const file = event.currentTarget.files?.[0]
          event.currentTarget.value = ''
          if (file) void save(file)
        }} />
    </div>
    <p id="test-case-json-format" className="lesson-empty">
      Формат JSON <code>{'{"test_cases":[{"input":"x = 1, y = 2","output":"3"}]}'}</code>
    </p>
    {pending && <p className="loading" role="status">Сохраняем тест-кейсы…</p>}
    {error && <p className="form-message" role="alert">{error}</p>}
    {draft && <form className="glass-card lesson-content-form" aria-label="Новый тест-кейс"
      onSubmit={event => { event.preventDefault(); void save(draft) }}>
      <fieldset className="test-case-input" disabled={pending} aria-describedby="test-case-input-hint">
        <legend>Ввод</legend>
        {draft.variables.map(({ id, name, value }, index) => <div className="test-case-variable" key={id}>
          <div className="course-text-entry">
            <input aria-label={`Имя переменной ${index + 1}`} placeholder="Имя" value={name} autoFocus
              autoComplete="off" spellCheck={false}
              onChange={event => changeVariable(id, 'name', event.currentTarget.value)} />
          </div>
          <span aria-hidden="true">=</span>
          <div className="course-text-entry">
            <textarea aria-label={`Значение переменной ${index + 1}`} placeholder="Значение" value={value}
              rows={1} spellCheck={false} onChange={event => changeVariable(id, 'value', event.currentTarget.value)} />
          </div>
          {draft.variables.length > 1 && <button className="test-case-variable-action" type="button"
            aria-label={`Удалить переменную ${index + 1}`}
            onClick={() => setDraft({ ...draft, variables: draft.variables.filter(variable => variable.id !== id) })}>
            ×
          </button>}
        </div>)}
        <button className="test-case-variable-action" type="button" aria-label="Добавить переменную"
          disabled={draft.variables.length >= MAX_TEST_CASE_ARGUMENTS}
          onClick={() => setDraft({ ...draft, variables: [...draft.variables, { id: nextVariableId.current++, name: '', value: '' }] })}>
          +
        </button>
        <p id="test-case-input-hint" className="lesson-empty">
          До {MAX_TEST_CASE_ARGUMENTS} аргументов на тест-кейс. Для именованных переменных укажите значения и ожидаемый вывод в формате JSON.
          {' '}Для обычного ввода оставьте имя пустым.
        </p>
      </fieldset>
      <div className="course-writing-field">
        <label htmlFor="test-case-output">Ожидаемый вывод</label>
        <div className="course-text-entry">
          <textarea id="test-case-output" value={draft.output} disabled={pending}
            onChange={event => setDraft({ ...draft, output: event.currentTarget.value })} />
        </div>
      </div>
      <div className="lesson-content-actions">
        <button type="submit" disabled={pending}>Сохранить</button>
        <button type="button" disabled={pending} onClick={() => { setDraft(null); setError('') }}>Отмена</button>
      </div>
    </form>}
    {cases.length === 0 ? <p className="lesson-empty">Тест-кейсов пока нет.</p> :
      <div className="glass-card test-case-results">
        {[...cases].sort((a, b) => a.position - b.position).map(testCase => <article className="test-case-result" key={testCase.id}>
          <h2>Тест-кейс {testCase.position}</h2>
          <dl>
            <div><dt>Ввод</dt><dd><pre>{testCase.input}</pre></dd></div>
            <div><dt>Ожидаемый вывод</dt><dd><pre>{testCase.output}</pre></dd></div>
          </dl>
        </article>)}
      </div>}
  </>
}
