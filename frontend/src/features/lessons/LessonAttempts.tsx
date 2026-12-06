import type { SessionRequest } from '../auth/AuthProvider'
import { useResource } from '../courses/useResource'
import { submissionsPath } from './submissionsPath'
import { LoadingRing } from '../../shared/ui/LoadingRing'

const statusLabels = {
  running: 'Проверяется',
  accepted: 'Принято',
  wrong_answer: 'Неверный ответ',
  compilation_error: 'Ошибка компиляции',
  runtime_error: 'Ошибка выполнения',
  time_limit_exceeded: 'Превышен лимит времени',
  memory_limit_exceeded: 'Превышен лимит памяти',
  system_error: 'Ошибка проверки',
}

export type SubmissionPreview = {
  id: number
  attempt: number
  status: string
  created_at: string
}

export type Submission = SubmissionPreview & {
  code: string
  execution_time_ms: number | null
  memory_bytes: number | null
  error_message: string | null
  total_passed: number
  failed_test_position: number | null
  wrong_answer_details: { input: string; expected_output: string; actual_output: string | null } | null
}

const attemptDate = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeStyle: 'short' })
const attemptNumber = new Intl.NumberFormat('ru-RU')

function AttemptStatus({ status }: { status: string }) {
  const label = Object.hasOwn(statusLabels, status) ? statusLabels[status as keyof typeof statusLabels] : 'Неизвестный статус'
  return <span className="lesson-attempt-status" data-status={status}>{label}</span>
}

export function LessonAttempts({ courseId, lessonId, contentId, request, onSelect }: {
  courseId: string
  lessonId: number
  contentId: number
  request: SessionRequest
  onSelect: (attempt: SubmissionPreview, button: HTMLButtonElement) => void
}) {
  const { result, retry } = useResource<SubmissionPreview[]>(
    `${submissionsPath(courseId, lessonId, contentId)}/preview`, request,
  )

  if (result.status === 'loading') return <LoadingRing label="Загружаем попытки" />
  if (result.status === 'error') return <div className="lesson-feedback">
    <p role="alert">Не удалось загрузить попытки.</p>
    <button className="lesson-dialog-button" type="button" onClick={retry}>Повторить</button>
  </div>
  if (result.data.length === 0) return <p>Попыток пока нет.</p>

  return <ol className="plain-list lesson-attempts" role="list">{result.data.map(attempt =>
    <li key={attempt.id}>
      <button type="button" onClick={event => onSelect(attempt, event.currentTarget)}>
        <span className="lesson-attempt-info">
          <span>Попытка №{attempt.attempt}</span>
          <time dateTime={attempt.created_at}>{attemptDate.format(new Date(attempt.created_at))}</time>
        </span>
        <AttemptStatus status={attempt.status} />
      </button>
    </li>,
  )}</ol>
}

export function LessonSubmissionLog({ submission }: { submission: Submission }) {
  const wrongAnswer = submission.wrong_answer_details

  return <div className="lesson-submission-log">
    <AttemptStatus status={submission.status} />
    <dl className="lesson-submission-metrics">
      <div><dt>Пройдено тестов</dt><dd>{submission.total_passed}</dd></div>
      {submission.failed_test_position !== null && <div><dt>Непройденный тест</dt><dd>№{submission.failed_test_position}</dd></div>}
      {submission.execution_time_ms !== null && <div><dt>Время выполнения</dt><dd>{attemptNumber.format(submission.execution_time_ms)} мс</dd></div>}
      {submission.memory_bytes !== null && <div><dt>Память</dt><dd>{attemptNumber.format(submission.memory_bytes)} байт</dd></div>}
    </dl>
    {submission.error_message && <dl className="lesson-test-case-values">
      <dt>Сообщение проверки</dt><dd><pre>{submission.error_message}</pre></dd>
    </dl>}
    {wrongAnswer && <dl className="lesson-test-case-values">
      <dt>Ввод</dt><dd><pre>{wrongAnswer.input}</pre></dd>
      <dt>Ожидаемый вывод</dt><dd><pre>{wrongAnswer.expected_output}</pre></dd>
      <dt>Фактический вывод</dt><dd><pre>{wrongAnswer.actual_output ?? 'Нет вывода.'}</pre></dd>
    </dl>}
  </div>
}
