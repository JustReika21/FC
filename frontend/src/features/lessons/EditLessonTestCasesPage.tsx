import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ApiError, errorMessage, post } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import { Pagination } from '../../shared/ui/Pagination'
import type { SessionRequest } from '../auth/AuthProvider'
import { CourseFieldHelp } from '../courses/CourseFieldHelp'
import { OwnedCoursePage } from '../courses/OwnedCoursePage'
import { useResource, useInvalidateResource } from '../courses/useResource'
import {
  MAX_TEST_CASE_ARGUMENTS, checkTestCaseOutput, readTestCases, readTestCaseVariables, writeTestCase,
  type PaginatedTestCaseSet, type TestCase, type TestCaseVariable, type TestCaseWrite,
} from './lessonTestCases'
import { TestCaseValue } from './TestCaseValue'
import { LoadingRing } from '../../shared/ui/LoadingRing'

type TestCaseDraft = {
  variables: (TestCaseVariable & { id: number })[]
  output: string
  original?: TestCase & { variables: TestCaseVariable[] }
}

export function EditLessonTestCasesPage() {
  const { lessonId = '', contentId = '' } = useParams()
  return <OwnedCoursePage mode="edit-lesson">{(_, courseId, request) => {
    if (!/^\d+$/.test(lessonId) || !/^\d+$/.test(contentId)) return <h1>Задание не найдено</h1>
    const lessonPath = `/courses/${courseId}/lessons/${lessonId}`
    const path = `${lessonPath}/contents/${contentId}/test_cases`
    return <section className="test-case-editor" aria-label="Тест-кейсы задания">
      <TestCaseEditor key={path} path={path} request={request} />
    </section>
  }}</OwnedCoursePage>
}

function TestCaseEditor({ path, request }: { path: string; request: SessionRequest }) {
  const showToast = useToast()
  const [params] = useSearchParams()
  const requestedPage = Number(params.get('page'))
  const page = Number.isSafeInteger(requestedPage) && requestedPage >= 1 ? requestedPage : 1
  const invalidate = useInvalidateResource()
  const loadCases = useCallback(async (url: string, options: { signal: AbortSignal }) => {
    try {
      return await request<PaginatedTestCaseSet>(url, options)
    } catch (error) {
      if (error instanceof ApiError && error.status === 404 && error.message === 'Тест-кейсы не найдены') return null
      throw error
    }
  }, [request])
  const { result, refreshing, retry } = useResource(`${path}?page=${page}`, loadCases, request)
  const casePage = result.status === 'success' ? result.data : null
  const noCases = result.status === 'success' && casePage === null
  const canWrite = result.status === 'success'
  const outsidePages = page > 1 && (noCases || (casePage !== null && page > casePage.pages))
  const [draft, setDraft] = useState<TestCaseDraft | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [pendingMessage, setPendingMessage] = useState('')
  const upload = useRef<HTMLInputElement>(null)
  const nextVariableId = useRef(1)
  const inFlight = useRef<AbortController | null>(null)
  useEffect(() => () => inFlight.current?.abort(), [])

  const pending = Boolean(pendingMessage)
  const original = draft?.original
  const inputChanged = draft && original && (draft.variables.length !== original.variables.length ||
    draft.variables.some(({ name, value }, index) => {
      const previous = original.variables[index]
      return name !== previous.name || value !== previous.value
    }))
  const outputChanged = draft && original && draft.output !== original.output

  async function mutate(action: (signal: AbortSignal) => Promise<void>, message: string, success: string, closeDraft = false) {
    if (inFlight.current || !canWrite || refreshing) return
    const controller = new AbortController()
    inFlight.current = controller
    setPendingMessage(message)
    setError('')
    try {
      await action(controller.signal)
      if (controller.signal.aborted) return
      invalidate(path, request)
      invalidate(`${path}/preview`, request)
      retry()
      showToast(success)
      if (closeDraft) setDraft(null)
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof SyntaxError ? cause.message : errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPendingMessage('')
    }
  }

  function importCases(file: File) {
    return mutate(async signal => {
      const testCases = await readTestCases(file)
      if (!signal.aborted) await request(path, { ...post({ test_cases: testCases }), signal })
    }, 'Сохраняем тест-кейсы…', 'Тест-кейсы импортированы.')
  }

  function editCase(testCase: TestCase) {
    const parsed = readTestCaseVariables(testCase.input)
    const variables = parsed.length ? parsed : [{ name: '', value: testCase.input }]
    setDeleteTarget(null)
    setError('')
    setDraft({
      original: { ...testCase, variables }, output: testCase.output,
      variables: variables.map(variable => ({ ...variable, id: nextVariableId.current++ })),
    })
  }

  function saveDraft() {
    if (!draft || (original && !inputChanged && !outputChanged)) return
    return mutate(async signal => {
      if (!original) {
        const testCase = writeTestCase(draft.variables, draft.output)
        await request(path, { ...post({ test_cases: [testCase] }), signal })
        return
      }

      const changes: Partial<TestCaseWrite> = {}
      if (inputChanged) changes.input = writeTestCase(draft.variables, draft.output).input
      if (outputChanged) {
        if (!inputChanged && original.variables[0].name) checkTestCaseOutput(draft.output)
        changes.output = draft.output
      }
      await request(`${path}/${original.id}`, { ...post(changes), method: 'PATCH', signal })
    }, 'Сохраняем тест-кейс…', original ? 'Тест-кейс изменён.' : 'Тест-кейс добавлен.', true)
  }

  function deleteCase(testCase: TestCase) {
    if (!window.confirm(`Удалить тест-кейс ${testCase.position}?`)) return
    setDeleteTarget(testCase.id)
    return mutate(async signal => {
      await request(`${path}/${testCase.id}`, { method: 'DELETE', signal })
    }, 'Удаляем тест-кейс…', 'Тест-кейс удалён.')
  }

  function changeVariable(id: number, field: keyof TestCaseVariable, value: string) {
    if (!draft) return
    setDraft({ ...draft, variables: draft.variables.map(variable =>
      variable.id === id ? { ...variable, [field]: value } : variable,
    ) })
  }

  const formInList = original && casePage?.test_cases.some(testCase => testCase.id === original.id)
  const feedbackInList = !draft && casePage?.test_cases.some(testCase => testCase.id === deleteTarget)
  const mutationFeedback = <>
    {pending && <LoadingRing label={pendingMessage} />}
    {error && <p className="form-message" role="alert">{error}</p>}
  </>
  const caseForm = draft && <form className="glass-card lesson-content-form"
    aria-label={original ? `Редактирование тест-кейса ${original.position}` : 'Новый тест-кейс'}
    onSubmit={event => { event.preventDefault(); void saveDraft() }}>
      {original && <h3 className="test-case-edit-heading">Редактирование тест-кейса {original.position}</h3>}
      {mutationFeedback}
      <fieldset className="test-case-input" disabled={pending} aria-labelledby="test-case-input-label"
        aria-describedby="test-case-input-hint">
        <legend><span className="course-field-label">
          <span id="test-case-input-label">Ввод</span>
          <CourseFieldHelp id="test-case-input-hint" label="Ввод">
            До {MAX_TEST_CASE_ARGUMENTS} аргументов на тест-кейс. Для именованных переменных укажите значения и ожидаемый вывод в формате JSON.
            {' '}Для обычного ввода оставьте имя пустым.
          </CourseFieldHelp>
        </span></legend>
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
      </fieldset>
      <div className="course-writing-field test-case-output">
        <label htmlFor="test-case-output">Ожидаемый вывод</label>
        <div className="course-text-entry">
          <textarea id="test-case-output" value={draft.output} disabled={pending} rows={1}
            onChange={event => setDraft({ ...draft, output: event.currentTarget.value })} />
        </div>
      </div>
      <div className="lesson-content-actions">
        <button type="submit" disabled={pending || refreshing || !canWrite || Boolean(original && !inputChanged && !outputChanged)}>Сохранить</button>
        <button type="button" disabled={pending} onClick={() => { setDraft(null); setError('') }}>Отмена</button>
      </div>
    </form>

  return <>
    {canWrite && <>
      <div className="course-edit-actions">
        <button type="button" disabled={pending || refreshing || draft !== null} onClick={() => {
          setDeleteTarget(null)
          setError('')
          setDraft({ variables: [{ id: 0, name: '', value: '' }], output: '' })
        }}>Добавить тест-кейс</button>
        <button type="button" disabled={pending || refreshing || Boolean(original)} aria-describedby="test-case-json-format"
          onClick={() => upload.current?.click()}>Загрузить JSON</button>
        <input type="file" accept=".json,application/json" aria-label="Файл JSON" hidden ref={upload}
          onChange={event => {
            const file = event.currentTarget.files?.[0]
            event.currentTarget.value = ''
            if (file) {
              setDeleteTarget(null)
              void importCases(file)
            }
          }} />
      </div>
      <p id="test-case-json-format" className="lesson-empty">
        Формат JSON <code>{'{"test_cases":[{"input":"x = 1, y = 2","output":"3"}]}'}</code>
      </p>
    </>}
    {!draft && !feedbackInList && mutationFeedback}
    {!formInList && caseForm}
    {result.status === 'loading' && <LoadingRing label="Загружаем тест-кейсы" size="page" />}
    {result.status === 'error' && <div className="lesson-feedback">
      <p role="alert">{errorMessage(result.error)}</p>
      <button type="button" onClick={retry}>Повторить</button>
    </div>}
    {(noCases || casePage?.test_cases.length === 0) && <div className="lesson-empty">
      <p>{casePage?.total ? 'На этой странице нет тест-кейсов.' : 'Тест-кейсов пока нет.'}</p>
      {outsidePages && <Link className="glass-button" to="?page=1">К первой странице</Link>}
    </div>}
    {casePage && casePage.test_cases.length > 0 &&
      <div className="glass-card test-case-results">
        {casePage.test_cases.map(testCase => <article className="test-case-result" key={testCase.id}>
          <header className="test-case-result-header">
            <h2 aria-label={`Тест-кейс ${testCase.position}`}>{testCase.position}</h2>
            <div className="test-case-result-actions">
              <button className="glass-button" type="button" disabled={pending || refreshing || draft !== null}
                onClick={() => editCase(testCase)} aria-label={`Изменить тест-кейс ${testCase.position}`}
                title="Изменить"><span aria-hidden="true">✎</span></button>
              <button className="glass-button" type="button" disabled={pending || refreshing || draft !== null}
                onClick={() => void deleteCase(testCase)} aria-label={`Удалить тест-кейс ${testCase.position}`}
                title="Удалить"><span aria-hidden="true">×</span></button>
            </div>
          </header>
          <dl>
            <div><dt>Ввод</dt><dd><TestCaseInput input={testCase.input} /></dd></div>
            <div><dt>Ожидаемый вывод</dt><dd><TestCaseValue value={testCase.output} /></dd></div>
          </dl>
          {original?.id === testCase.id && caseForm}
          {feedbackInList && deleteTarget === testCase.id && (error || pending) &&
            <div className="test-case-result-feedback">{mutationFeedback}</div>}
        </article>)}
      </div>}
    {casePage && <Pagination page={page} pages={casePage.pages} label="Страницы тест-кейсов" />}
  </>
}

function TestCaseInput({ input }: { input: string }) {
  const variables = readTestCaseVariables(input)
  if (!variables.length) return <TestCaseValue value={input} />
  return <>{variables.map(({ name, value }, index) =>
    <TestCaseValue key={`${name}-${index}`} value={`${name} = ${value}`} />)}</>
}
