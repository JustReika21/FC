import { act, cleanup, fireEvent, render, renderHook, screen, waitFor, waitForElementToBeRemoved, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import { App } from '../src/app/App'
import defaultCover from '../src/features/courses/assets/default.jpg'
import { LessonAttempts } from '../src/features/lessons/LessonAttempts'
import type { TestCaseSet } from '../src/features/lessons/lessonTestCases'
import { useLessonRun } from '../src/features/lessons/useLessonRun'
import { request } from '../src/shared/api/client'

type Handler = (path: string, options: RequestInit) => Response | Promise<Response> | undefined
const json = (value: unknown, status = 200) => Response.json(value, { status })
const emptyCatalog = { courses: [], page: 1, pages: 0, total: 0 }

function testCasePage(cases: TestCaseSet['test_cases'], page = 1) {
  const limit = 50
  return json({
    test_cases: cases.slice((page - 1) * limit, page * limit),
    page, limit, total: cases.length, pages: Math.ceil(cases.length / limit),
  })
}

function setup(path: string, handler: Handler) {
  const fetcher = vi.fn(async (url: string, options: RequestInit) => {
    const result = await handler(url.replace('/api/v1', ''), options)
    if (result) return result
    if (url === '/api/v1/auth/refresh') return json({}, 404)
    if (url === '/api/v1/courses?page=1') return json(emptyCatalog)
    if (/^\/api\/v1\/enrollments\/\d+\?page=1$/.test(url)) return json({ ...emptyCatalog, limit: 10 })
    throw new Error('Неожиданный запрос ' + url)
  })
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
  return fetcher
}

afterEach(() => { cleanup(); sessionStorage.clear(); vi.unstubAllGlobals() })

it('загружает попытки по пути курса, урока и блока', async () => {
  const fetcher = vi.fn().mockResolvedValue(json([]))
  vi.stubGlobal('fetch', fetcher)
  render(<LessonAttempts courseId="5" lessonId={10} contentId={7} request={request} onSelect={vi.fn()} />)

  expect(await screen.findByText('Попыток пока нет.')).toBeTruthy()
  expect(fetcher).toHaveBeenCalledExactlyOnceWith(
    '/api/v1/courses/5/lessons/10/contents/7/submissions/preview', expect.anything(),
  )
})

it('отправляет решение и проверяет результат по вложенным путям', async () => {
  vi.useFakeTimers()
  try {
    const fetcher = vi.fn()
      .mockResolvedValueOnce(json({ id: 21, status: 'running' }, 201))
      .mockResolvedValueOnce(json({ id: 21, status: 'accepted' }))
    vi.stubGlobal('fetch', fetcher)
    const { result } = renderHook(() => useLessonRun('5', 10, 7, request, true))

    await act(() => result.current.run('print(1)'))
    expect(fetcher).toHaveBeenNthCalledWith(1, '/api/v1/courses/5/lessons/10/contents/7/submissions', expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ code: 'print(1)', language: 'python' }),
    }))

    await act(() => vi.advanceTimersByTimeAsync(1000))
    expect(fetcher).toHaveBeenNthCalledWith(2, '/api/v1/courses/5/lessons/10/contents/7/submissions/21', expect.anything())
    expect(result.current.state.status).toBe('complete')
  } finally {
    vi.useRealTimers()
  }
})

it('подсвечивает код Python, меняет отступы клавишами Tab и Enter и отправляет решение', async () => {
  vi.stubGlobal('matchMedia', () => ({ matches: true }))
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  Object.defineProperty(HTMLDialogElement.prototype, 'show', {
    configurable: true,
    value(this: HTMLDialogElement) { this.open = true },
  })

  try {
    const lessonPath = '/courses/5/lessons/10'
    const taskPath = `${lessonPath}/contents/7`
    const starterCode = 'def solve():\nreturn 1'
    const fetcher = setup(lessonPath, path => {
      if (path === lessonPath) return json({
        ...lessons[1],
        contents: [{ id: 7, type: 'python', position: 1, content: 'Верните число 1.', default_code: starterCode }],
      })
      if (path === `${taskPath}/test_cases/preview`) return json({ test_cases: [] })
      if (path === `${taskPath}/submissions`) return json({ id: 21, status: 'accepted' }, 201)
      return courseSession(path)
    })

    fireEvent.click(await screen.findByRole('button', { name: 'Открыть задание — Python' }))
    const dialog = screen.getByRole('dialog')
    const task = within(dialog)
    const editor = task.getByRole<HTMLTextAreaElement>('textbox', { name: 'Код — Python' })
    expect(dialog.querySelector('.python-keyword')?.textContent).toBe('def')
    const gutter = dialog.querySelector<HTMLElement>('.lesson-code-line-numbers')
    expect(gutter?.textContent?.trim()).toBe('1\n2')
    editor.scrollTop = 24
    fireEvent.scroll(editor)
    expect(gutter?.scrollTop).toBe(24)
    const indentStart = starterCode.indexOf('return')
    editor.setSelectionRange(indentStart, indentStart)
    expect(fireEvent.keyDown(editor, { key: 'Tab' })).toBe(false)
    const solution = 'def solve():\n    return 1'
    expect(editor.value).toBe(solution)
    expect(editor.selectionStart).toBe(indentStart + 4)
    editor.setSelectionRange(solution.length, solution.length)
    expect(fireEvent.keyDown(editor, { key: 'Tab', shiftKey: true })).toBe(false)
    expect(editor.value).toBe(starterCode)
    expect(editor.selectionStart).toBe(starterCode.length)
    fireEvent.keyDown(editor, { key: 'Tab', shiftKey: true })
    expect(editor.value).toBe(starterCode)
    editor.setSelectionRange(indentStart, indentStart)
    fireEvent.keyDown(editor, { key: 'Tab' })
    fireEvent.keyDown(editor, { key: 'm', code: 'KeyM', ctrlKey: true })
    expect(fireEvent.keyDown(editor, { key: 'Tab', shiftKey: true })).toBe(true)

    fireEvent.click(task.getByRole('button', { name: 'Запустить' }))
    await waitFor(() => expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}/submissions`, expect.objectContaining({
      method: 'POST', body: JSON.stringify({ code: solution, language: 'python' }),
    })))
    fireEvent.click(task.getByRole('button', { name: 'Сбросить код' }))
    expect(editor.value).toBe(starterCode)

    for (const [source, indent] of [
      ['def solve(value):', '    '],
      ['def solve(value):\n    if value: # Проверка', '        '],
      ['def solve(values):\n    for value in values:', '        '],
      ['def solve(value):\n    return value', '    '],
      ['def solve(\n    value,\n    ):', '    '],
      ['def solve(value):\n    value = "if value:"', '    '],
    ]) {
      fireEvent.change(editor, { target: { value: source } })
      editor.setSelectionRange(source.length, source.length)
      expect(fireEvent.keyDown(editor, { key: 'Enter' })).toBe(false)
      expect(editor.value).toBe(`${source}\n${indent}`)
      expect(dialog.querySelector('.python-variable')?.textContent).toMatch(/^values?$/)
    }
    const dictionary = 'data = {"key":'
    fireEvent.change(editor, { target: { value: dictionary } })
    editor.setSelectionRange(dictionary.length, dictionary.length)
    expect(fireEvent.keyDown(editor, { key: 'Enter' })).toBe(true)

    fireEvent.change(editor, { target: { value: 'def solve():\n        return 1' } })
    editor.setSelectionRange(indentStart + 8, indentStart + 8)
    expect(fireEvent.keyDown(editor, { key: 'Backspace' })).toBe(false)
    expect(editor.value).toBe(solution)
    expect(editor.selectionStart).toBe(indentStart + 4)
    editor.setSelectionRange(solution.length, solution.length)
    expect(fireEvent.keyDown(editor, { key: 'Backspace' })).toBe(true)
    editor.setSelectionRange(indentStart, indentStart + 4)
    expect(fireEvent.keyDown(editor, { key: 'Backspace' })).toBe(true)
    fireEvent.click(task.getByRole('button', { name: 'Сбросить код' }))
  } finally {
    Reflect.deleteProperty(HTMLDialogElement.prototype, 'show')
  }
})

it('открывает сохранённую попытку по пути курса, урока и блока', async () => {
  vi.stubGlobal('matchMedia', () => ({ matches: true }))
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  Object.defineProperty(HTMLDialogElement.prototype, 'show', {
    configurable: true,
    value(this: HTMLDialogElement) { this.open = true },
  })

  try {
    const attempt = { id: 21, attempt: 1, status: 'accepted', created_at: '2026-01-01T12:00:00Z' }
    setup('/courses/5/lessons/10', path => {
      if (path === '/courses/5/lessons/10') return json({
        ...lessons[1],
        contents: [{ id: 7, type: 'python', position: 1, content: 'Выведите число 1.' }],
      })
      if (path === '/courses/5/lessons/10/contents/7/test_cases/preview') return json({ test_cases: [] })
      if (path === '/courses/5/lessons/10/contents/7/submissions/preview') return json([attempt])
      if (path === '/courses/5/lessons/10/contents/7/submissions/21') return json({
        ...attempt, code: 'print(1)', total_passed: 1, failed_test_position: null,
        execution_time_ms: null, memory_bytes: null, error_message: null, wrong_answer_details: null,
      })
      return courseSession(path)
    })

    fireEvent.click(await screen.findByRole('button', { name: 'Открыть задание — Python' }))
    const task = within(screen.getByRole('dialog'))
    fireEvent.click(task.getByRole('button', { name: 'Попытки' }))
    fireEvent.click(await task.findByRole('button', { name: /Попытка №1/ }))
    expect(await task.findByText('print(1)')).toBeTruthy()
  } finally {
    Reflect.deleteProperty(HTMLDialogElement.prototype, 'show')
  }
})

it('показывает главную и открывает каталог из меню и с главной', async () => {
  const fetcher = setup('/', () => undefined)
  expect(screen.getByRole('heading', { name: 'FC', level: 1 })).toBeTruthy()
  expect(fetcher).not.toHaveBeenCalledWith('/api/v1/courses?page=1', expect.anything())

  const coursesLink = screen.getByRole('link', { name: 'Курсы' })
  expect(coursesLink.getAttribute('href')).toBe('/courses')
  fireEvent.click(coursesLink)
  expect(await screen.findByText('Курсов пока нет.')).toBeTruthy()
  expect(coursesLink.getAttribute('aria-current')).toBe('page')

  fireEvent.click(screen.getByRole('link', { name: 'FC' }))
  expect(coursesLink.hasAttribute('aria-current')).toBe(false)
  const catalogLink = within(screen.getByRole('region', { name: 'Учиться на практике' }))
    .getByRole('link', { name: 'Смотреть курсы' })
  expect(catalogLink.className).toBe('glass-button')
  fireEvent.click(catalogLink)
  expect(await screen.findByRole('heading', { name: 'Каталог курсов' })).toBeTruthy()

  fireEvent.click(screen.getByRole('link', { name: 'FC' }))
  const createCourse = within(screen.getByRole('region', { name: 'Создавать свои курсы' }))
    .getByRole('link', { name: 'Создать курс' })
  expect(createCourse.getAttribute('href')).toBe('/courses/new')
  fireEvent.click(createCourse)
  expect(await within(screen.getByRole('main')).findByRole('link', { name: 'Войдите' })).toBeTruthy()
})

it('показывает обложки из каталога и подставляет стандартную при ошибке', async () => {
  const cover = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZsAAAAASUVORK5CYII='
  setup('/courses', path => {
    if (path === '/courses?page=1') return json({
      ...emptyCatalog,
      courses: [
        { id: 3, title: 'Алгебра', description: null, cover },
        { id: 4, title: 'Геометрия', description: null },
      ],
      pages: 1,
      total: 2,
    })
  })

  const algebra = await screen.findByRole('link', { name: 'Алгебра' })
  const image = algebra.querySelector('img')!
  const geometry = screen.getByRole('link', { name: 'Геометрия' })
  expect(image.getAttribute('src')).toBe(cover)
  expect(geometry.querySelector('img')?.getAttribute('src')).toBe(defaultCover)
  fireEvent.error(image)
  expect(image.getAttribute('src')).toBe(defaultCover)
})

it('загружает страницу каталога из URL и отменяет её запрос при переходе', async () => {
  let firstSignal: AbortSignal | null | undefined
  setup('/courses?page=2', (path, options) => {
    if (path === '/courses?page=2') {
      firstSignal = options.signal
      return json({ courses: [{ id: 3, title: 'Алгебра' }], pages: 3, total: 21 })
    }
    if (path === '/courses?page=3') return json({ courses: [{ id: 4, title: 'Геометрия' }], pages: 3, total: 21 })
  })
  expect(await screen.findByRole('heading', { name: 'Алгебра' })).toBeTruthy()
  fireEvent.click(screen.getByRole('link', { name: 'Далее →' }))
  expect(await screen.findByRole('heading', { name: 'Геометрия' })).toBeTruthy()
  expect(firstSignal?.aborted).toBe(true)
  const previous = screen.getByRole('link', { name: '← Назад' })
  expect(previous.getAttribute('href')).toBe('/courses?page=2')
  fireEvent.click(previous)
  expect(await screen.findByRole('heading', { name: 'Алгебра' })).toBeTruthy()
})

it('показывает предыдущий каталог сразу и обновляет его после ответа сервера', async () => {
  let catalogRequests = 0
  let finishRefresh!: (response: Response) => void
  setup('/courses', path => {
    if (path === '/courses?page=1') {
      if (++catalogRequests > 1) return new Promise(resolve => { finishRefresh = resolve })
      return json({ ...emptyCatalog, courses: [{ id: 5, title: 'Оптика' }], total: 1, pages: 1 })
    }
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика' })
    if (path === '/courses/5/lessons') return json([])
  })

  expect(screen.getByRole('status', { name: 'Загружаем курсы' })).toBeTruthy()
  fireEvent.click(await screen.findByRole('link', { name: 'Оптика' }))
  await screen.findByRole('heading', { name: 'Оптика' })
  fireEvent.click(screen.getByRole('link', { name: '← К каталогу' }))

  expect(catalogRequests).toBe(2)
  expect(screen.getByRole('link', { name: 'Оптика' })).toBeTruthy()
  expect(screen.queryByRole('status', { name: 'Загружаем курсы' })).toBeNull()
  await act(async () => finishRefresh(json({
    ...emptyCatalog, courses: [{ id: 5, title: 'Основы оптики' }], total: 1, pages: 1,
  })))
  expect(screen.getByRole('link', { name: 'Основы оптики' })).toBeTruthy()
})

it('оставляет название курса при сбое уроков и повторяет только запрос списка', async () => {
  let attempts = 0
  const fetcher = setup('/courses/5', path => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', description: null })
    if (path === '/courses/5/lessons') return ++attempts === 1 ? json({}, 503) : json([])
  })
  expect(await screen.findByText('Не удалось загрузить уроки.')).toBeTruthy()
  expect(screen.getByRole('heading', { name: 'Оптика' })).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByText('В этом курсе пока нет уроков.')).toBeTruthy()
  expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/courses/5'))).toHaveLength(1)
})

it('показывает гостю уроки по позиции и закрывает переходы', async () => {
  setup('/courses/5', path => {
    if (path === '/courses/5') return json({ title: 'Курс' })
    if (path.endsWith('/lessons')) return json([{ id: 2, position: 3, title: 'Практика' }, { id: 1, position: 1, title: 'Введение' }])
  })
  await screen.findAllByText('Закрыт')
  const [first, second] = screen.getAllByRole('listitem')
  expect(within(first).getByText('Введение')).toBeTruthy()
  expect(within(second).getByText('Практика')).toBeTruthy()
  expect(within(screen.getByRole('list')).queryByRole('link')).toBeNull()
})

const lessons = [
  { id: 30, position: 3, title: 'Линзы' },
  { id: 10, position: 1, title: 'Свет' },
  { id: 20, position: 2, title: 'Отражение' },
]

function courseSession(path: string) {
  if (path === '/auth/refresh') return json({ access_token: 'course-token' })
  if (path === '/auth/me') return json({ id: 1, email: 'anna@example.org' })
  if (path === '/courses/5') return json({ id: 5, title: 'Оптика' })
  if (path === '/courses/5/lessons') return json(lessons)
  if (path === '/enrollments/5/total_completed_lessons') return json(0)
  if (path === '/enrollments/5/progress') return json({}, 404)
}

it('показывает автору ссылку на редактор и проверяет автора по данным курса после перехода', async () => {
  const fetcher = setup('/courses/5', path => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === '/courses/5/lessons') return json([])
    return courseSession(path)
  })

  const edit = await screen.findByRole('link', { name: 'Редактировать' })
  expect(edit.getAttribute('href')).toBe('/courses/5/edit')
  expect(fetcher.mock.calls.filter(([url]) => url === '/api/v1/courses/5')).toHaveLength(1)
  fireEvent.click(edit)
  expect(await screen.findByRole('button', { name: 'Оптика' })).toBeTruthy()
  const firstLesson = await screen.findByRole('link', { name: /Добавить урок.*0\/1000/ })
  expect(within(firstLesson).getByText('Урок 1')).toBeTruthy()
  expect(fetcher.mock.calls.filter(([url]) => url === '/api/v1/courses/5')).toHaveLength(2)
})

it.each([false, true])('скрывает ссылку на редактор от зрителя с активной сессией %s', async authenticated => {
  setup('/courses/5', path => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 2 })
    if (path === '/courses/5/lessons') return json([])
    if (authenticated) return courseSession(path)
  })

  await screen.findByRole('link', { name: authenticated ? 'Профиль' : 'Войти' })
  await screen.findByRole('heading', { name: 'Оптика' })
  expect(screen.queryByRole('link', { name: 'Редактировать' })).toBeNull()
})

it('при прямом переходе в редактор повторяет проверку после сбоя и показывает отказ', async () => {
  let attempts = 0
  setup('/courses/5/edit/', path => {
    if (path === '/courses/5') return ++attempts === 1 ? json({}, 503) : json({ id: 5, title: 'Оптика', author_id: 2 })
    return courseSession(path)
  })

  expect(await screen.findByText('Не удалось проверить право на редактирование.')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить проверку' }))
  expect(await screen.findByText('Редактировать курс может только его автор.')).toBeTruthy()
  expect(screen.queryByRole('link', { name: /Добавить урок/ })).toBeNull()
})

it('показывает, что курс не найден, при прямом переходе в редактор', async () => {
  setup('/courses/5/edit/', path => path === '/courses/5' ? json({}, 404) : courseSession(path))
  expect(await screen.findByRole('heading', { name: 'Курс не найден' })).toBeTruthy()
})

it('предлагает гостю войти при прямом переходе в редактор', async () => {
  const fetcher = setup('/courses/5/edit/', () => undefined)
  expect(await screen.findByText('Войдите', { selector: 'main a' })).toHaveProperty('pathname', '/login')
  expect(fetcher.mock.calls.some(([url]) => url === '/api/v1/courses/5')).toBe(false)
})

it('открывает поля курса по одному нажатию, показывает счётчики и сохраняет изменения', async () => {
  let course = { id: 5, title: 'Оптика', description: 'Обзор', author_id: 1, total_lessons: 0 }
  const updates: unknown[] = []
  setup('/courses/5/edit/', (path, options) => {
    if (path === '/courses/5') {
      if (options.method === 'PATCH') {
        expect(new Headers(options.headers).get('Authorization')).toBe('Bearer course-token')
        const changes = JSON.parse(String(options.body))
        updates.push(changes)
        if (updates.length === 1) return json({ detail: 'Не удалось сохранить курс.' }, 503)
        course = { ...course, ...changes }
      }
      return json(course)
    }
    if (path === '/courses/5/lessons') return json([])
    return courseSession(path)
  })

  const editor = await screen.findByRole('form', { name: 'Редактирование курса' })
  expect(within(editor).queryByRole('button', { name: 'Сохранить' })).toBeNull()
  fireEvent.click(within(editor).getByRole('button', { name: 'Оптика' }))
  const title = within(editor).getByRole('textbox', { name: 'Название курса' })
  expect(document.activeElement).toBe(title)
  expect(within(editor).getByText('6/64')).toBeTruthy()
  fireEvent.click(within(editor).getByRole('button', { name: 'Обзор' }))
  expect(within(editor).getByText('5/4096')).toBeTruthy()
  fireEvent.change(title, { target: { value: 'Свет' } })
  const description = within(editor).getByRole('textbox', { name: 'Описание' })
  expect(document.activeElement).toBe(description)
  fireEvent.change(description, { target: { value: '  О свете  ' } })
  fireEvent.click(within(editor).getByRole('button', { name: 'Сохранить' }))
  expect(await within(editor).findByRole('alert')).toHaveProperty('textContent', 'Не удалось сохранить курс.')
  expect(description).toHaveProperty('value', '  О свете  ')
  fireEvent.click(within(editor).getByRole('button', { name: 'Сохранить' }))
  fireEvent.click(await within(editor).findByRole('button', { name: 'О свете' }))
  fireEvent.change(within(editor).getByRole('textbox', { name: 'Описание' }), { target: { value: 'Новый обзор' } })
  fireEvent.click(within(editor).getByRole('button', { name: 'Сохранить' }))
  expect(await within(editor).findByRole('button', { name: 'Новый обзор' })).toBeTruthy()
  expect(updates).toEqual([
    { title: 'Свет', description: 'О свете' },
    { title: 'Свет', description: 'О свете' },
    { description: 'Новый обзор' },
  ])
})

it('добавляет урок из редактора по маршруту курса и обновляет список', async () => {
  let currentLessons = lessons
  const fetcher = setup('/courses/5/edit/', (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === '/courses/5/lessons') {
      if (options.method === 'POST') {
        currentLessons = [...currentLessons, { id: 40, position: 4, title: 'Дифракция' }]
        return json({ id: 40 }, 201)
      }
      return json(currentLessons)
    }
    return courseSession(path)
  })

  const listSection = await screen.findByRole('region', { name: 'Уроки курса' })
  const add = await within(listSection).findByRole('link', { name: /Добавить урок.*3\/1000/ })
  expect(within(add).getByText('Урок 4')).toBeTruthy()
  expect(add.getAttribute('href')).toBe('/courses/5/lessons/new')
  const rows = within(listSection).getAllByRole('listitem')
  expect(rows.map(item => item.textContent?.match(/Урок \d/)?.[0])).toEqual(['Урок 1', 'Урок 2', 'Урок 3'])
  expect(rows.map(item => item.firstElementChild?.className)).toEqual(Array(3).fill('lesson-row lesson-available'))
  fireEvent.click(add)
  const title = await screen.findByRole('textbox', { name: 'Название урока' })
  const create = screen.getByRole('button', { name: 'Создать урок' })
  fireEvent.change(title, { target: { value: '  Дифракция  ' } })
  expect(screen.getByText('9/64')).toBeTruthy()
  fireEvent.click(create)

  expect(await screen.findByText('Дифракция')).toBeTruthy()
  const next = screen.getByRole('link', { name: /Добавить урок.*4\/1000/ })
  expect(within(next).getByText('Урок 5')).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith('/api/v1/courses/5/lessons', expect.objectContaining({
    method: 'POST',
    headers: new Headers({ Authorization: 'Bearer course-token', 'Content-Type': 'application/json' }),
    body: JSON.stringify({ title: 'Дифракция', position: 1000 }),
  }))
})

it('открывает редактор из строки урока, показывает материалы по позиции и сохраняет название', async () => {
  const fetcher = setup('/courses/5/edit/', (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === '/courses/5/lessons/30' && options.method === 'PATCH') return json({ title: 'Тонкие линзы' })
    if (path === '/courses/5/lessons/30') return json({
      ...lessons[0],
      contents: [
        { id: 5, type: 'python', position: 2, content: 'Рассчитайте расстояние.', default_code: 'distance = 0' },
        { id: 4, type: 'text', position: 1, content: '**Краткая теория**', default_code: null },
        { id: 6, type: 'java', position: 3, content: 'Выведите результат.', default_code: null },
      ],
    })
    return courseSession(path)
  })

  const edit = await screen.findByRole('link', { name: /Линзы.*Изменить/ })
  expect(edit.getAttribute('href')).toBe('/courses/5/lessons/30/edit')
  expect(screen.queryByText('Закрыт')).toBeNull()
  expect(edit.querySelector('.lesson-lock')).toBeNull()
  fireEvent.click(edit)

  const heading = await screen.findByRole('button', { name: 'Линзы' })
  const theory = screen.getByText('Краткая теория')
  const task = screen.getByRole('figure', { name: 'Задание на Python' })
  expect(theory.compareDocumentPosition(task) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  expect(within(task).getByText('Рассчитайте расстояние.')).toBeTruthy()
  expect(within(task).getByRole('button', { name: 'Открыть задание — Python' })).toBeTruthy()
  expect(within(screen.getByRole('figure', { name: 'Задание на Java' })).getByText('Выведите результат.')).toBeTruthy()
  expect(fetcher.mock.calls.some(([url]) => url.includes('/enrollments/'))).toBe(false)

  fireEvent.click(heading)
  const title = screen.getByRole('textbox', { name: 'Название урока' })
  expect(document.activeElement).toBe(title)
  expect(screen.getByText('5/64')).toBeTruthy()
  fireEvent.change(title, { target: { value: ' Тонкие линзы ' } })
  fireEvent.click(screen.getByRole('button', { name: 'Сохранить' }))
  expect(await screen.findByRole('button', { name: 'Тонкие линзы' })).toBeTruthy()
  expect(screen.getByText('Краткая теория')).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith('/api/v1/courses/5/lessons/30', expect.objectContaining({
    method: 'PATCH',
    headers: new Headers({ Authorization: 'Bearer course-token', 'Content-Type': 'application/json' }),
    body: JSON.stringify({ title: 'Тонкие линзы' }),
  }))
})

it('редактирует текстовый блок урока и сохраняет черновик при ошибке', async () => {
  const lessonPath = '/courses/1/lessons/1'
  const original = '**Теория** и [ссылка](/courses/1) с `print(1)`.\n\n```python\nprint(1)\n```'
  const edited = '## Новая теория\n\n    print(1)'
  const block = { id: 4, type: 'text', position: 1, content: original, default_code: null }
  let attempts = 0
  const fetcher = setup(`${lessonPath}/edit`, (path, options) => {
    if (path === '/courses/1') return json({ id: 1, title: 'Python', author_id: 1 })
    if (path === lessonPath) return json({ id: 1, title: 'Первый урок', position: 1, contents: [block] })
    if (path === `${lessonPath}/contents/4` && options.method === 'PATCH') {
      attempts += 1
      if (attempts === 1) return json({ detail: 'Не удалось сохранить текст.' }, 500)
      return json({ ...block, content: edited })
    }
    return courseSession(path)
  })

  const trigger = await screen.findByRole('button', { name: 'Редактировать текстовый блок' })
  expect(trigger).toHaveProperty('className', 'course-edit-text')
  expect(trigger).toHaveProperty('textContent', 'Изменить')
  expect(screen.queryByRole('button', { name: 'Скопировать код' })).toBeNull()
  const [inline, snippet] = screen.getAllByRole('button', { name: 'Изменить текстовый блок' })
  expect(inline.querySelector('[data-line-number]')).toBeNull()
  expect(snippet.querySelector('[data-line-number]')?.getAttribute('data-line-number')).toBe('1')
  fireEvent.click(inline)
  let form = within(screen.getByRole('form', { name: 'Редактирование текстового блока' }))
  let field = form.getByRole('textbox', { name: 'Текст' })
  expect(field).toHaveProperty('value', original)
  expect(document.activeElement).toBe(field)
  expect(form.queryByRole('button', { name: 'Сохранить' })).toBeNull()
  fireEvent.change(field, { target: { value: '   ' } })
  expect(form.getByRole('button', { name: 'Сохранить' })).toHaveProperty('disabled', true)
  fireEvent.click(form.getByRole('button', { name: 'Отмена' }))
  expect(screen.getByRole('link', { name: 'ссылка' }).getAttribute('href')).toBe('/courses/1')
  expect(attempts).toBe(0)

  const edit = screen.getByRole('button', { name: 'Редактировать текстовый блок' })
  expect(document.activeElement).toBe(edit)
  fireEvent.keyDown(screen.getAllByRole('button', { name: 'Изменить текстовый блок' })[1], { key: 'Enter' })
  form = within(screen.getByRole('form', { name: 'Редактирование текстового блока' }))
  field = form.getByRole('textbox', { name: 'Текст' })
  fireEvent.change(field, { target: { value: edited } })
  fireEvent.click(form.getByRole('button', { name: 'Сохранить' }))
  expect(await form.findByRole('alert')).toHaveProperty('textContent', 'Не удалось сохранить текст.')
  expect(field).toHaveProperty('value', edited)
  fireEvent.click(form.getByRole('button', { name: 'Сохранить' }))

  expect(await screen.findByRole('heading', { name: 'Новая теория' })).toBeTruthy()
  expect(screen.queryByRole('form', { name: 'Редактирование текстового блока' })).toBeNull()
  expect(fetcher).toHaveBeenCalledWith(`/api/v1${lessonPath}/contents/4`, expect.objectContaining({
    method: 'PATCH',
    headers: new Headers({ Authorization: 'Bearer course-token', 'Content-Type': 'application/json' }),
    body: JSON.stringify({ content: edited }),
  }))
})

it('добавляет текстовый блок и задание Python с повтором сохранения после ошибки', async () => {
  const contentsPath = '/courses/5/lessons/30/contents'
  let submissions = 0
  const fetcher = setup('/courses/5/lessons/30/edit', (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === '/courses/5/lessons/30') return json({ ...lessons[0], contents: [] })
    if (path === contentsPath && options.method === 'POST') {
      submissions += 1
      if (submissions === 2) return json({ detail: 'Не удалось сохранить блок.' }, 500)
      return json({ id: submissions }, 201)
    }
    return courseSession(path)
  })

  fireEvent.click(await screen.findByRole('button', { name: 'Добавить контент' }))
  expect(screen.queryByRole('button', { name: 'Добавить контент' })).toBeNull()
  const textForm = within(screen.getByRole('form', { name: 'Создание контента' }))
  const contentTypes = within(textForm.getByRole('group', { name: 'Тип контента' }))
  const textType = contentTypes.getByRole('radio', { name: 'Текст', checked: true })
  expect(document.activeElement).toBe(textType)
  expect(textType).toHaveProperty('value', 'text')
  expect(contentTypes.getByRole('radio', { name: 'Задание на Python' })).toHaveProperty('value', 'python')
  expect(textForm.queryByRole('textbox', { name: 'Стартовый код' })).toBeNull()
  const text = textForm.getByRole('textbox', { name: 'Текст', description: '0/4096' })
  fireEvent.change(text, { target: { value: '😀'.repeat(4097) } })
  expect(textForm.getByText('4097/4096').getAttribute('data-over-limit')).toBe('true')
  expect(textForm.getByRole('button', { name: 'Сохранить' })).toHaveProperty('disabled', true)
  fireEvent.change(text, { target: { value: '**Теория линз**' } })
  fireEvent.click(textForm.getByRole('button', { name: 'Сохранить' }))
  const theory = await screen.findByText('Теория линз')
  const add = screen.getByRole('button', { name: 'Добавить контент' })
  expect(theory.compareDocumentPosition(add) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  expect(document.activeElement).toBe(add)
  expect(screen.queryByRole('form', { name: 'Создание контента' })).toBeNull()

  fireEvent.click(add)
  const composer = screen.getByRole('form', { name: 'Создание контента' })
  expect(theory.compareDocumentPosition(composer) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  const pythonForm = within(composer)
  fireEvent.click(pythonForm.getByRole('radio', { name: 'Задание на Python' }))
  const condition = pythonForm.getByRole('textbox', { name: 'Условие задачи' })
  const starterCode = pythonForm.getByRole('textbox', { name: 'Стартовый код' })
  const code = 'def solve():\n    pass\n'
  fireEvent.change(condition, { target: { value: 'Рассчитайте фокус.' } })
  expect(pythonForm.getByText('18/4096')).toBeTruthy()
  fireEvent.change(starterCode, { target: { value: 'x'.repeat(4097) } })
  expect(pythonForm.getByRole('button', { name: 'Сохранить' })).toHaveProperty('disabled', true)
  fireEvent.change(starterCode, { target: { value: code } })
  expect(pythonForm.getByText(`${code.length}/4096`)).toBeTruthy()
  fireEvent.click(pythonForm.getByRole('button', { name: 'Сохранить' }))
  expect(await pythonForm.findByRole('alert')).toHaveProperty('textContent', 'Не удалось сохранить блок.')
  expect(condition).toHaveProperty('value', 'Рассчитайте фокус.')
  expect(starterCode).toHaveProperty('value', code)
  fireEvent.click(pythonForm.getByRole('button', { name: 'Сохранить' }))

  const task = await screen.findByRole('figure', { name: 'Задание на Python' })
  expect(theory.compareDocumentPosition(task) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  expect(within(task).getByText('Рассчитайте фокус.')).toBeTruthy()
  expect(within(task).getByRole('button', { name: 'Открыть задание — Python' })).toBeTruthy()
  const writes = fetcher.mock.calls.filter(([url]) => url === `/api/v1${contentsPath}`)
  expect(writes.map(([, options]) => JSON.parse(String(options.body)))).toEqual([
    { type: 'text', content: '**Теория линз**', position: 100, default_code: null },
    { type: 'python', content: 'Рассчитайте фокус.', position: 100, default_code: code },
    { type: 'python', content: 'Рассчитайте фокус.', position: 100, default_code: code },
  ])
})

it('сохраняет правки задания и открывает страницу тест-кейсов', async () => {
  const confirm = vi.fn(() => false)
  vi.stubGlobal('confirm', confirm)
  vi.stubGlobal('matchMedia', () => ({ matches: true }))
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  Object.defineProperty(HTMLDialogElement.prototype, 'show', {
    configurable: true,
    value(this: HTMLDialogElement) { this.open = true },
  })

  try {
    const lessonPath = '/courses/5/lessons/30'
    const taskPath = `${lessonPath}/contents/7`
    const testCase = { input: 'x = 1, items = [2, 3]', output: '3' }
    const cases: TestCaseSet['test_cases'] = []
    const fetcher = setup(`${lessonPath}/edit`, (path, options) => {
      if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
      if (path === lessonPath) return json({
        ...lessons[0],
        contents: [{ id: 7, position: 1, type: 'python', content: 'Старое условие.', default_code: 'print(1)' }],
      })
      if (path === taskPath && options.method === 'PATCH') {
        return json({ type: 'python', position: 1, content: 'Новое условие.', default_code: 'print(2)' })
      }
      if (path === `${taskPath}/test_cases/preview`) return json({ test_cases: [] })
      if (path === `${taskPath}/test_cases?page=1`) {
        return cases.length ? testCasePage(cases) : json({ message: 'Тест-кейсы не найдены' }, 404)
      }
      if (path === `${taskPath}/test_cases` && options.method === 'POST') {
        cases.push({ id: 1, position: 1, ...testCase })
        return json({ test_cases: cases }, 201)
      }
      return courseSession(path)
    })

    fireEvent.click(await screen.findByRole('button', { name: 'Открыть задание — Python' }))
    const task = within(screen.getByRole('dialog', { name: 'Задание' }))
    const save = task.getByRole('button', { name: 'Сохранить' })
    expect(save).toHaveProperty('disabled', true)
    expect(task.queryByRole('button', { name: 'Запустить' })).toBeNull()
    const condition = task.getByRole('textbox', { name: 'Условие' })
    const code = task.getByRole('textbox', { name: 'Код — Python' })
    const addCases = task.getByRole('link', { name: 'Добавить тест-кейсы' })
    expect(addCases.getAttribute('href')).toBe(`${taskPath}/edit`)

    fireEvent.change(condition, { target: { value: 'Новое условие.' } })
    fireEvent.click(addCases)
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining('несохранённые изменения'))
    expect(condition).toHaveProperty('value', 'Новое условие.')
    fireEvent.change(condition, { target: { value: 'Старое условие.' } })
    fireEvent.change(code, { target: { value: 'print(2)' } })
    fireEvent.click(addCases)
    expect(confirm).toHaveBeenCalledTimes(2)
    expect(code).toHaveProperty('value', 'print(2)')
    expect(screen.getByRole('dialog', { name: 'Задание' })).toBeTruthy()

    fireEvent.change(condition, { target: { value: 'Новое условие.' } })
    fireEvent.click(save)

    const card = within(screen.getByRole('figure', { name: 'Задание на Python' }))
    expect(await card.findByText('Новое условие.')).toBeTruthy()
    expect(save).toHaveProperty('disabled', true)
    expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}`, expect.objectContaining({
      method: 'PATCH',
      headers: new Headers({ Authorization: 'Bearer course-token', 'Content-Type': 'application/json' }),
      body: JSON.stringify({ content: 'Новое условие.', default_code: 'print(2)' }),
    }))
    fireEvent.click(addCases)
    expect(confirm).toHaveBeenCalledTimes(2)
    expect(await screen.findByText('Тест-кейсов пока нет.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Добавить тест-кейс' }))
    const form = within(screen.getByRole('form', { name: 'Новый тест-кейс' }))
    const help = form.getByRole('button', { name: 'Подсказка к полю «Ввод»' })
    expect(form.queryByRole('tooltip')).toBeNull()
    fireEvent.click(help)
    expect(form.getByRole('tooltip').textContent).toContain('До 5 аргументов на тест-кейс.')
    fireEvent.keyDown(help, { key: 'Escape' })
    expect(form.queryByRole('tooltip')).toBeNull()
    fireEvent.change(form.getByRole('textbox', { name: 'Имя переменной 1' }), { target: { value: ' x ' } })
    fireEvent.change(form.getByRole('textbox', { name: 'Значение переменной 1' }), { target: { value: '1' } })
    const addVariable = form.getByRole('button', { name: 'Добавить переменную' })
    fireEvent.click(addVariable)
    const secondName = form.getByRole('textbox', { name: 'Имя переменной 2' })
    expect(document.activeElement).toBe(secondName)
    fireEvent.change(secondName, { target: { value: 'items' } })
    fireEvent.change(form.getByRole('textbox', { name: 'Значение переменной 2' }), { target: { value: '[2, 3]' } })
    fireEvent.click(addVariable)
    fireEvent.click(addVariable)
    fireEvent.click(addVariable)
    expect(form.getAllByRole('textbox', { name: /Имя переменной/ })).toHaveLength(5)
    expect(addVariable).toHaveProperty('disabled', true)
    fireEvent.click(addVariable)
    expect(form.queryByRole('textbox', { name: 'Имя переменной 6' })).toBeNull()
    fireEvent.click(form.getByRole('button', { name: 'Удалить переменную 5' }))
    expect(addVariable).toHaveProperty('disabled', false)
    fireEvent.click(form.getByRole('button', { name: 'Удалить переменную 4' }))
    fireEvent.click(form.getByRole('button', { name: 'Удалить переменную 3' }))
    expect(form.queryByRole('textbox', { name: 'Имя переменной 3' })).toBeNull()
    const output = form.getByRole('textbox', { name: 'Ожидаемый вывод' })
    expect(output.getAttribute('rows')).toBe('1')
    fireEvent.change(output, { target: { value: '3' } })
    fireEvent.click(form.getByRole('button', { name: 'Сохранить' }))
    expect(await screen.findByRole('heading', { name: 'Тест-кейс 1' })).toBeTruthy()
    expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}/test_cases`, expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ test_cases: [testCase] }),
    }))
  } finally {
    Reflect.deleteProperty(HTMLDialogElement.prototype, 'show')
  }
})

it('проверяет JSON для именованного ввода и принимает обычный многострочный ввод', async () => {
  const taskPath = '/courses/5/lessons/30/contents/7'
  const cases: TestCaseSet['test_cases'] = []
  const fetcher = setup(`${taskPath}/edit`, (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === `${taskPath}/test_cases?page=1`) return testCasePage(cases)
    if (path === `${taskPath}/test_cases` && options.method === 'POST') {
      const { test_cases } = JSON.parse(String(options.body))
      cases.push({ id: 1, position: 1, ...test_cases[0] })
      return json({ test_cases: cases }, 201)
    }
    return courseSession(path)
  })

  fireEvent.click(await screen.findByRole('button', { name: 'Добавить тест-кейс' }))
  const form = within(screen.getByRole('form', { name: 'Новый тест-кейс' }))
  const name = form.getByRole('textbox', { name: 'Имя переменной 1' })
  const value = form.getByRole('textbox', { name: 'Значение переменной 1' })
  const save = form.getByRole('button', { name: 'Сохранить' })
  fireEvent.change(name, { target: { value: 'x' } })
  fireEvent.change(value, { target: { value: '1\n2' } })
  fireEvent.change(form.getByRole('textbox', { name: 'Ожидаемый вывод' }), { target: { value: '3' } })
  fireEvent.click(save)
  expect((await screen.findByRole('alert')).textContent).toContain('Укажите значение переменной «x» в формате JSON.')
  expect(fetcher.mock.calls.some(([, options]) => options?.method === 'POST' && options.body)).toBe(false)

  fireEvent.change(name, { target: { value: '' } })
  fireEvent.change(value, { target: { value: 'a = 1, b = 2, c = 3, d = 4, e = 5, f = 6' } })
  fireEvent.click(save)
  expect((await screen.findByRole('alert')).textContent).toContain('Можно указать не более 5 входных аргументов.')
  expect(fetcher.mock.calls.some(([, options]) => options?.method === 'POST' && options.body)).toBe(false)

  fireEvent.change(value, { target: { value: '1\n2' } })
  fireEvent.click(save)
  expect(await screen.findByRole('heading', { name: 'Тест-кейс 1' })).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}/test_cases`, expect.objectContaining({
    method: 'POST',
    body: JSON.stringify({ test_cases: [{ input: '1\n2', output: '3' }] }),
  }))
})

it('проверяет лимит аргументов при загрузке JSON с учётом строковых значений', async () => {
  const taskPath = '/courses/5/lessons/30/contents/7'
  const fiveArguments = 'a = 1, b = 2, c = 3, d = [4, 5], e = ' + JSON.stringify({ text: 'цитата ", f = 6' })
  const rawInput = 'строка, a = 1, b = 2, c = 3, d = 4, e = 5, f = 6'
  let cases: TestCaseSet['test_cases'] = []
  const fetcher = setup(`${taskPath}/edit`, (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === `${taskPath}/test_cases?page=1`) return testCasePage(cases)
    if (path === `${taskPath}/test_cases?page=2`) return testCasePage(cases, 2)
    if (path === `${taskPath}/test_cases` && options.method === 'POST') {
      const { test_cases } = JSON.parse(String(options.body))
      cases = test_cases.map((testCase: object, index: number) => ({
        ...testCase, id: index + 1, position: index + 1,
      }))
      return json({ test_cases: cases }, 201)
    }
    return courseSession(path)
  })

  await screen.findByRole('button', { name: 'Загрузить JSON' })
  const upload = screen.getByLabelText('Файл JSON')
  function importCases(...inputs: string[]) {
    const body = JSON.stringify({ test_cases: inputs.map(input => ({ input, output: '3' })) })
    const file = Object.assign(new File([body], 'cases.json'), { text: async () => body })
    fireEvent.change(upload, { target: { files: [file] } })
    return body
  }

  importCases(fiveArguments, `${fiveArguments},\u0085f = 6`)
  expect((await screen.findByRole('alert')).textContent).toContain('В тест-кейсе 2 можно указать не более 5')
  expect(fetcher.mock.calls.some(([, options]) => options?.method === 'POST' && options.body)).toBe(false)

  const body = importCases(fiveArguments, rawInput, ...Array.from({ length: 49 }, (_, index) => String(index)))
  expect(await screen.findByRole('heading', { name: 'Тест-кейс 50' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: 'Тест-кейс 51' })).toBeNull()
  fireEvent.click(screen.getByRole('link', { name: 'Далее →' }))
  expect(await screen.findByRole('heading', { name: 'Тест-кейс 51' })).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}/test_cases`, expect.objectContaining({ method: 'POST', body }))
})

it('открывает вторую страницу тест-кейсов по URL и возвращается на первую после повторной загрузки', async () => {
  const taskPath = '/courses/5/lessons/30/contents/7'
  const cases = Array.from({ length: 51 }, (_, index) => ({
    id: index + 1, position: index + 1, input: String(index), output: String(index * 2),
  }))
  let pageTwoAttempts = 0
  let pageTwoSignal: AbortSignal | null | undefined
  let finishRefresh!: (response: Response) => void
  setup(`${taskPath}/edit?page=2`, (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === `${taskPath}/test_cases?page=1`) return testCasePage(cases, 1)
    if (path === `${taskPath}/test_cases?page=2`) {
      expect(new Headers(options.headers).get('Authorization')).toBe('Bearer course-token')
      pageTwoSignal = options.signal
      pageTwoAttempts++
      if (pageTwoAttempts === 1) return json({ message: 'Сервис недоступен' }, 503)
      if (pageTwoAttempts === 2) return testCasePage(cases, 2)
      return new Promise(resolve => { finishRefresh = resolve })
    }
    return courseSession(path)
  })

  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Сервис недоступен')
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('heading', { name: 'Тест-кейс 51' })).toHaveProperty('textContent', '51')
  const pager = within(screen.getByRole('navigation', { name: 'Страницы тест-кейсов' }))
  expect(pager.getByText('Страница 2 из 2').getAttribute('aria-current')).toBe('page')
  const previous = pager.getByRole('link', { name: '← Назад' })
  expect(previous.getAttribute('href')).toBe(`${taskPath}/edit?page=1`)
  expect(pager.queryByRole('link', { name: 'Далее →' })).toBeNull()
  fireEvent.click(previous)
  expect(await screen.findByRole('heading', { name: 'Тест-кейс 1' })).toBeTruthy()
  expect(screen.queryByRole('heading', { name: 'Тест-кейс 51' })).toBeNull()
  expect(pageTwoSignal?.aborted).toBe(true)

  fireEvent.click(screen.getByRole('link', { name: 'Далее →' }))
  expect(screen.getByRole('heading', { name: 'Тест-кейс 51' })).toBeTruthy()
  expect(screen.queryByRole('status', { name: 'Загружаем тест-кейсы' })).toBeNull()
  const edit = screen.getByRole('button', { name: 'Изменить тест-кейс 51' })
  expect(edit).toHaveProperty('disabled', true)
  await act(async () => finishRefresh(testCasePage(cases, 2)))
  expect(edit).toHaveProperty('disabled', false)
})

it('показывает аргументы построчно и отдельно раскрывает длинные значения и вывод', async () => {
  const taskPath = '/courses/5/lessons/30/contents/7'
  const longValue = JSON.stringify({ text: 'цитата ", n = 6 ' + 'длинное значение '.repeat(20) })
  const output = 'первая строка\nвторая строка'
  const height = vi.spyOn(Element.prototype, 'scrollHeight', 'get').mockImplementation(function (this: Element) {
    return this.classList.contains('test-case-value-text') &&
      (this.textContent?.includes('длинное значение') || this.textContent === output) ? 80 : 0
  })
  try {
    setup(`${taskPath}/edit`, path => {
      if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
      if (path === `${taskPath}/test_cases?page=1`) return testCasePage([
        { id: 1, position: 1, input: `items = ${longValue}, limit = 2`, output },
        { id: 2, position: 2, input: '1\n2', output: '3' },
      ])
      return courseSession(path)
    })

    const value = await screen.findByRole('button', { name: /^items = / })
    const result = screen.getByRole('button', { name: /^первая строка\s+вторая строка$/ })
    expect(value.textContent).toBe(`items = ${longValue}`)
    expect(screen.getByText('limit = 2')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'limit = 2' })).toBeNull()
    expect(screen.getByText('1 2').textContent).toBe('1\n2')

    expect(value.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(value)
    expect(value.getAttribute('aria-expanded')).toBe('true')
    expect(result.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(result)
    expect(result.getAttribute('aria-expanded')).toBe('true')
    fireEvent.click(value)
    fireEvent.click(result)
    expect(value.getAttribute('aria-expanded')).toBe('false')
    expect(result.getAttribute('aria-expanded')).toBe('false')
  } finally {
    height.mockRestore()
  }
})

it('редактирует сохранённый тест-кейс на месте и сохраняет черновик при ошибке', async () => {
  const taskPath = '/courses/5/lessons/30/contents/7'
  let testCase = { id: 12, position: 1, input: 'x=1, items = [2, 3]', output: '3' }
  let attempts = 0
  const fetcher = setup(`${taskPath}/edit`, (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === `${taskPath}/test_cases?page=1`) return testCasePage([testCase])
    if (path === `${taskPath}/test_cases/12` && options.method === 'PATCH') {
      if (++attempts === 1) return json({ message: 'Не удалось сохранить тест-кейс' }, 503)
      testCase = { ...testCase, ...JSON.parse(String(options.body)) }
      return json(testCase)
    }
    return courseSession(path)
  })

  fireEvent.click(await screen.findByRole('button', { name: 'Изменить тест-кейс 1' }))
  const formElement = screen.getByRole('form', { name: 'Редактирование тест-кейса 1' })
  const form = within(formElement)
  expect(form.getByRole('textbox', { name: 'Имя переменной 1' })).toHaveProperty('value', 'x')
  expect(form.getByRole('textbox', { name: 'Значение переменной 2' })).toHaveProperty('value', '[2, 3]')
  const save = form.getByRole('button', { name: 'Сохранить' })
  expect(save).toHaveProperty('disabled', true)
  const output = form.getByRole('textbox', { name: 'Ожидаемый вывод' })
  fireEvent.change(output, { target: { value: '9' } })
  fireEvent.click(save)
  expect(await form.findByRole('alert')).toHaveProperty('textContent', 'Не удалось сохранить тест-кейс')
  expect(output).toHaveProperty('value', '9')
  fireEvent.click(save)
  expect(await screen.findByText('9', { selector: '.test-case-value-text' })).toBeTruthy()
  expect(screen.queryByRole('form', { name: 'Редактирование тест-кейса 1' })).toBeNull()
  expect(fetcher).toHaveBeenLastCalledWith(`/api/v1${taskPath}/test_cases?page=1`, expect.anything())
  expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}/test_cases/12`, expect.objectContaining({
    method: 'PATCH', body: JSON.stringify({ output: '9' }),
    headers: new Headers({ Authorization: 'Bearer course-token', 'Content-Type': 'application/json' }),
  }))
  expect(testCase.input).toBe('x=1, items = [2, 3]')

  fireEvent.click(screen.getByRole('button', { name: 'Изменить тест-кейс 1' }))
  const secondForm = within(screen.getByRole('form', { name: 'Редактирование тест-кейса 1' }))
  fireEvent.change(secondForm.getByRole('textbox', { name: 'Значение переменной 1' }), { target: { value: '2' } })
  fireEvent.click(secondForm.getByRole('button', { name: 'Сохранить' }))
  expect(await screen.findByText('x = 2')).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}/test_cases/12`, expect.objectContaining({
    method: 'PATCH', body: JSON.stringify({ input: 'x = 2, items = [2, 3]' }),
  }))
})

it('удаляет тест-кейс после подтверждения и перечитывает текущую страницу', async () => {
  const confirm = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true)
  vi.stubGlobal('confirm', confirm)
  const taskPath = '/courses/5/lessons/30/contents/7'
  const cases = [{ id: 12, position: 1, input: '1\n2', output: '3' }]
  const fetcher = setup(`${taskPath}/edit`, (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === `${taskPath}/test_cases?page=1`) return cases.length ? testCasePage(cases)
      : json({ message: 'Тест-кейсы не найдены' }, 404)
    if (path === `${taskPath}/test_cases/12` && options.method === 'DELETE') {
      cases.pop()
      return new Response(null, { status: 204 })
    }
    return courseSession(path)
  })

  const remove = await screen.findByRole('button', { name: 'Удалить тест-кейс 1' })
  fireEvent.click(remove)
  expect(confirm).toHaveBeenCalledWith('Удалить тест-кейс 1?')
  expect(fetcher.mock.calls.some(([, options]) => options?.method === 'DELETE')).toBe(false)
  fireEvent.click(remove)
  expect(await screen.findByText('Тест-кейсов пока нет.')).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith(`/api/v1${taskPath}/test_cases/12`, expect.objectContaining({
    method: 'DELETE', headers: new Headers({ Authorization: 'Bearer course-token' }),
  }))
})

it('проверяет владельца курса при прямом открытии редактора урока', async () => {
  const fetcher = setup('/courses/5/lessons/30/edit', path => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 2 })
    return courseSession(path)
  })
  expect(await screen.findByRole('heading', { name: 'Редактирование урока недоступно' })).toBeTruthy()
  expect(screen.queryByRole('textbox', { name: 'Название урока' })).toBeNull()
  expect(fetcher.mock.calls.some(([url]) => url.includes('/lessons/30'))).toBe(false)
})

it('проверяет автора и при прямом переходе к созданию урока', async () => {
  setup('/courses/5/lessons/new', path => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 2 })
    return courseSession(path)
  })

  expect(await screen.findByText('Добавлять уроки может только автор курса.')).toBeTruthy()
  expect(screen.queryByRole('textbox', { name: 'Название урока' })).toBeNull()
})

it('показывает форму из навигации и открывает созданный курс после исправления ошибки', async () => {
  let attempts = 0
  const fetcher = setup('/', (path, options) => {
    if (path === '/courses' && options.method === 'POST') {
      return ++attempts === 1 ? json({ detail: 'Не удалось создать курс.' }, 503) : json({ id: 5 }, 201)
    }
    return courseSession(path)
  })
  fireEvent.click(await screen.findByRole('link', { name: 'Создать курс' }))

  const title = screen.getByRole('textbox', { name: 'Название курса' })
  const submit = screen.getByRole('button', { name: 'Создать курс' })
  fireEvent.change(title, { target: { value: ' Я ' } })
  fireEvent.click(submit)
  expect(screen.getByRole('alert').textContent).toBe('Название должно содержать от 2 до 64 символов.')
  expect(attempts).toBe(0)

  fireEvent.change(title, { target: { value: ' Оптика ' } })
  fireEvent.click(submit)
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Не удалось создать курс.')
  expect(title).toHaveProperty('value', ' Оптика ')
  fireEvent.click(submit)
  expect(await screen.findByRole('heading', { name: 'Оптика' })).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith('/api/v1/courses', expect.objectContaining({
    method: 'POST',
    headers: new Headers({ Authorization: 'Bearer course-token', 'Content-Type': 'application/json' }),
    body: JSON.stringify({ title: 'Оптика', description: null }),
  }))
})

it('предлагает войти гостю, который открыл страницу создания курса напрямую', async () => {
  setup('/courses/new', () => undefined)
  expect(await screen.findByText('Войдите', { selector: 'main a' })).toHaveProperty('pathname', '/login')
  expect(screen.queryByRole('link', { name: 'Создать курс' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Создать курс' })).toBeNull()
})

it('открывает пройденный и следующий урок по их ID и блокирует последующие', async () => {
  const fetcher = setup('/courses/5', path => {
    if (path === '/enrollments/5/total_completed_lessons') return json(1)
    if (path === '/courses/5/lessons/20') return json({ ...lessons[2], contents: [] })
    return courseSession(path)
  })
  const first = await screen.findByRole('link', { name: /Свет/ })
  const next = screen.getByRole('link', { name: /Отражение/ })
  expect(within(first).getByText('Пройден')).toBeTruthy()
  expect(within(next).getByText('Доступен')).toBeTruthy()
  expect(first.getAttribute('href')).toBe('/courses/5/lessons/10')
  expect(next.getAttribute('href')).toBe('/courses/5/lessons/20')
  expect(within(screen.getByRole('list')).getAllByRole('link')).toHaveLength(2)
  expect(screen.getByText('Закрыт').closest('li')?.textContent).toContain('Линзы')
  fireEvent.click(next)
  expect(await screen.findByRole('heading', { name: 'Отражение' })).toBeTruthy()
  expect(screen.getByText('Урок 2')).toBeTruthy()
  expect(screen.getByRole('link', { name: '← К курсу' }).getAttribute('href')).toBe('/courses/5')
  for (const url of ['/enrollments/5/total_completed_lessons', '/courses/5/lessons/20']) {
    expect(fetcher).toHaveBeenCalledWith('/api/v1' + url, expect.objectContaining({ headers: new Headers({ Authorization: 'Bearer course-token' }) }))
  }
})

it.each([200, 404])('при нулевом счётчике учитывает ответ о зачислении %i', async status => {
  setup('/courses/5', path => {
    if (path === '/enrollments/5/total_completed_lessons') return json(0)
    if (path === '/enrollments/5/progress') return json(0, status)
    return courseSession(path)
  })
  await screen.findAllByText('Закрыт')
  const links = within(screen.getByRole('list')).queryAllByRole('link')
  expect(links).toHaveLength(status === 200 ? 1 : 0)
  if (status === 200) {
    expect(links[0].getAttribute('href')).toBe('/courses/5/lessons/10')
    expect(screen.getByText('Вы записаны')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Записаться' })).toBeNull()
  } else {
    expect(screen.getByRole('button', { name: 'Записаться' })).toBeTruthy()
  }
})

it('после записи на курс заменяет кнопку статусом и открывает первый урок', async () => {
  let attempts = 0
  const fetcher = setup('/courses/5', (path, options) => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === '/enrollments/5' && options.method === 'POST') {
      return ++attempts === 1 ? json({ message: 'Не удалось записаться.' }, 503) : json({ id: 8 }, 201)
    }
    return courseSession(path)
  })

  const enroll = await screen.findByRole('button', { name: 'Записаться' })
  const edit = screen.getByRole('link', { name: 'Редактировать' })
  expect(edit.previousElementSibling).toBe(enroll)
  fireEvent.click(enroll)
  expect(enroll).toHaveProperty('disabled', true)
  expect(enroll.getAttribute('aria-busy')).toBe('true')
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Не удалось записаться.')
  fireEvent.click(screen.getByRole('button', { name: 'Записаться' }))

  expect(await screen.findByText('Вы записаны')).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Записаться' })).toBeNull()
  expect(screen.getByRole('link', { name: /Свет/ }).getAttribute('href')).toBe('/courses/5/lessons/10')
  expect(screen.queryByRole('link', { name: /Отражение/ })).toBeNull()
  const posts = fetcher.mock.calls.filter(([url, options]) => url === '/api/v1/enrollments/5' && options.method === 'POST')
  expect(posts).toHaveLength(2)
  expect(posts[1][1].headers).toEqual(new Headers({ Authorization: 'Bearer course-token' }))
  expect(posts[1][1].body).toBeUndefined()
})

it('показывает статусы уроков только после загрузки и сохраняет их при возврате на курс', async () => {
  let finishProgress: ((response: Response) => void) | undefined
  setup('/courses/5', path => {
    if (path === '/enrollments/5/total_completed_lessons') {
      return new Promise<Response>(resolve => { finishProgress = resolve })
    }
    if (path === '/courses/5/lessons/20') return json({ ...lessons[2], contents: [] })
    return courseSession(path)
  })

  await screen.findByRole('status', { name: 'Проверяем доступ к урокам' })
  expect(screen.queryByRole('list')).toBeNull()
  await act(async () => finishProgress?.(json(1)))
  fireEvent.click(screen.getByRole('link', { name: /Отражение.*Доступен/ }))
  await screen.findByRole('heading', { name: 'Отражение' })

  finishProgress = undefined
  fireEvent.click(screen.getByRole('link', { name: '← К курсу' }))
  expect(screen.getByRole('link', { name: /Свет.*Пройден/ })).toBeTruthy()
  expect(screen.getByRole('link', { name: /Отражение.*Доступен/ })).toBeTruthy()
  expect(screen.queryByRole('status', { name: 'Проверяем доступ к урокам' })).toBeNull()
  await waitFor(() => expect(finishProgress).toBeTypeOf('function'))
  await act(async () => finishProgress?.(json(2)))
  expect(screen.getByRole('link', { name: /Отражение.*Пройден/ })).toBeTruthy()
})

it('скрывает список уроков при сбое счётчика и повторяет проверку', async () => {
  let attempts = 0
  setup('/courses/5', path => {
    if (path === '/enrollments/5/total_completed_lessons') return ++attempts === 1 ? json({}, 503) : json(1)
    return courseSession(path)
  })
  await screen.findByText('Не удалось проверить доступ к урокам.')
  expect(screen.queryByRole('list')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('link', { name: /Отражение/ })).toBeTruthy()
})

it('проверяет доступ при прямом переходе к закрытому уроку', async () => {
  setup('/courses/5/lessons/30', path => path === '/courses/5/lessons/30' ? json({}, 403) : courseSession(path))
  expect(await screen.findByRole('heading', { name: 'Урок недоступен' })).toBeTruthy()
})

it('показывает материалы по порядку, отмечает урок пройденным и открывает следующий', async () => {
  let finishSave: ((response: Response) => void) | undefined
  const fetcher = setup('/courses/5/lessons/10', path => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === '/courses/5/lessons/10') return json({
      ...lessons[1],
      completed: false,
      contents: [
        { id: 7, type: 'python', position: 2, content: 'Выведите число 1.', default_code: 'print(1)' },
        { id: 6, type: 'text', position: 1, content: 'Теория о свете' },
      ],
    })
    if (path === '/courses/5/lessons/10/completed') {
      return new Promise<Response>(resolve => { finishSave = resolve })
    }
    if (path === '/courses/5/lessons/20') return json({ ...lessons[2], completed: false, contents: [] })
    return courseSession(path)
  })
  const console = await screen.findByRole('figure')
  expect(screen.getByText('Теория о свете').compareDocumentPosition(console) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  expect(within(console).getByText('Задание')).toBeTruthy()
  expect(within(console).getByText('Выведите число 1.')).toBeTruthy()
  expect(within(console).getByText('Python')).toBeTruthy()
  expect(within(console).queryByText('print(1)')).toBeNull()
  const task = within(screen.getByRole('dialog', { hidden: true }))
  expect(task.getByText('Выведите число 1.')).toBeTruthy()
  expect(task.getByDisplayValue('print(1)')).toBeTruthy()
  const finish = await screen.findByRole('button', { name: 'Завершить урок' })
  expect(screen.queryByRole('button', { name: 'Редактировать текстовый блок' })).toBeNull()
  expect(fetcher.mock.calls.some(([url]) => url === '/api/v1/courses/5')).toBe(false)
  expect(screen.queryByRole('link', { name: '← Назад' })).toBeNull()
  fireEvent.click(finish)
  await waitFor(() => expect(finishSave).toBeTypeOf('function'))
  expect(screen.getByRole('heading', { name: 'Свет' })).toBeTruthy()
  expect(fetcher.mock.calls.some(([url]) => url === '/api/v1/courses/5/lessons/20')).toBe(false)
  await act(async () => finishSave?.(json(null, 201)))
  expect(await screen.findByRole('heading', { name: 'Отражение' })).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith('/api/v1/courses/5/lessons/10/completed', expect.objectContaining({
    method: 'POST',
    headers: new Headers({ Authorization: 'Bearer course-token' }),
  }))
  expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/completed'))).toHaveLength(1)
  expect(fetcher.mock.calls.some(([url]) => url.endsWith('/total_completed_lessons'))).toBe(false)
})

it('переходит дальше без отметки, если API вернул уже пройденный урок', async () => {
  const fetcher = setup('/courses/5/lessons/10', path => {
    if (path === '/courses/5/lessons/10') return json({ ...lessons[1], completed: true, contents: [] })
    if (path === '/courses/5/lessons/20') return json({ ...lessons[2], completed: false, contents: [] })
    return courseSession(path)
  })

  fireEvent.click(await screen.findByRole('button', { name: 'Далее' }))
  expect(await screen.findByRole('heading', { name: 'Отражение' })).toBeTruthy()
  expect(fetcher.mock.calls.some(([url]) => url.endsWith('/completed') || url.endsWith('/total_completed_lessons'))).toBe(false)
})

it('форматирует Markdown только в текстовых блоках урока и копирует код из консолей', async () => {
  let resizePreview: () => void = () => {}
  vi.stubGlobal('ResizeObserver', class {
    constructor(measure: () => void) { resizePreview = measure }
    observe() {}
    disconnect() {}
  })
  const writeText = vi.fn().mockResolvedValue(undefined)
  vi.stubGlobal('navigator', { clipboard: { writeText } })
  const code = 'def solve():\n    # Проверка\n    value = "__Свет__"\n\n    print(value)\n    return value'
  const taskText = '**Решите задачу.**\r\n\r\nif True:'
  setup('/courses/5/lessons/10', path => {
    if (path === '/courses/5/lessons/10') return json({
      ...lessons[1],
      contents: [
        {
          id: 6, type: 'text', position: 1,
          content: [
            '# Теория',
            '## Как работает свет',
            '### Отражение',
            'Это **важно** и __интересно__.',
            '- Обычный пункт\n- [x] Пункт с отметкой',
            '> Свет падает на зеркало.',
            '[К каталогу](/)',
            '```python\n' + code + '\n```',
            'Вызовите `solve()`.',
            '\\# Строка без заголовка',
            '\\*\\*без жирного\\*\\*',
            '\\_\\_без форматирования\\_\\_',
            '\\# \\_\\_Lorem Ipsum is simply dummy\\_\\_',
            '\\`\\`\\`без блока кода\\`\\`\\`',
            'Обратная косая черта: \\\\',
            'Это <mark>обычный текст</mark>.',
            '![Иллюстрация](/favicon.svg)',
          ].join('\n\n'),
        },
        { id: 7, type: 'python', position: 2, content: taskText },
      ],
    })
    return courseSession(path)
  })

  expect(await screen.findByRole('heading', { name: 'Как работает свет', level: 2 })).toBeTruthy()
  expect(screen.getByRole('heading', { name: 'Теория', level: 1 })).toBeTruthy()
  expect(screen.getByRole('heading', { name: 'Отражение', level: 3 })).toBeTruthy()
  expect(screen.getByText('важно').tagName).toBe('STRONG')
  expect(screen.getByText('интересно').tagName).toBe('EM')
  expect(screen.getByText('Обычный пункт').tagName).toBe('LI')
  expect(screen.getByText('[x] Пункт с отметкой')).toBeTruthy()
  expect(screen.queryByRole('checkbox')).toBeNull()
  expect(screen.getByText('Свет падает на зеркало.').closest('blockquote')).toBeTruthy()
  expect(screen.getByRole('link', { name: 'К каталогу' }).getAttribute('href')).toBe('/')
  const [block, inline] = screen.getAllByRole('button', { name: 'Скопировать код' })
  const codeHeading = screen.getByText('Пример кода', { selector: 'figcaption span' })
  expect(codeHeading.closest('figure.lesson-console')).toBe(block.closest('figure'))
  expect(codeHeading.nextElementSibling?.textContent).toBe('Python ⧉')
  expect(block.querySelector('code')?.textContent).toBe(code)
  expect(block.querySelector('.python-keyword')?.textContent).toBe('def')
  expect(Array.from(block.querySelectorAll('[data-line-number]'), line => line.getAttribute('data-line-number')))
    .toEqual(['1', '2', '3', '4', '5', '6'])
  expect(inline.closest('p')).toBeTruthy()
  expect(inline.querySelector('[data-line-number]')).toBeNull()
  fireEvent.click(screen.getByText('⧉', { selector: 'figcaption span' }))
  expect(await screen.findByText('Код скопирован в буфер обмена.')).toBeTruthy()
  expect(writeText).toHaveBeenNthCalledWith(1, code)
  fireEvent.keyDown(inline, { key: 'Enter' })
  expect(writeText).toHaveBeenNthCalledWith(2, 'solve()')
  await waitFor(() => expect(screen.getAllByText('Код скопирован в буфер обмена.')).toHaveLength(2))
  expect(screen.getByText('# Строка без заголовка').tagName).toBe('P')
  expect(screen.getByText('**без жирного**').tagName).toBe('P')
  expect(screen.getByText('__без форматирования__').tagName).toBe('P')
  expect(screen.getByText('# __Lorem Ipsum is simply dummy__').tagName).toBe('P')
  expect(screen.getByText('```без блока кода```').tagName).toBe('P')
  expect(screen.getByText('Обратная косая черта: \\').tagName).toBe('P')
  expect(screen.getByText('Это обычный текст.').querySelector('mark')).toBeNull()
  expect(screen.queryByRole('img', { name: 'Иллюстрация' })).toBeNull()
  const task = screen.getByRole('figure', { name: 'Задание на Python' })
  const source = task.querySelector<HTMLSpanElement>('.lesson-console-source')!
  const gutter = task.querySelector('.lesson-code-line-numbers')
  expect(source.textContent).toBe('**Решите задачу.**\n\nif True:')
  expect(gutter?.textContent).toBe('1\n2\n3')
  source.style.lineHeight = '24px'
  const bounds = source.getBoundingClientRect()
  vi.spyOn(source, 'getBoundingClientRect').mockReturnValue({ ...bounds, height: 120 })
  act(resizePreview)
  expect(gutter?.textContent).toBe('1\n2\n3\n4\n5')
  expect(task.querySelector('.lesson-syntax')).toBeNull()
})

it('возвращается к ближайшему предыдущему уроку без отметки о прохождении', async () => {
  const fetcher = setup('/courses/5/lessons/30', path => {
    if (path === '/courses/5/lessons/30') return json({ ...lessons[0], contents: [] })
    if (path === '/courses/5/lessons/20') return json({ ...lessons[2], contents: [] })
    return courseSession(path)
  })
  const previous = await screen.findByRole('link', { name: '← Назад' })
  expect(previous.getAttribute('href')).toBe('/courses/5/lessons/20')
  fireEvent.click(previous)
  expect(await screen.findByRole('heading', { name: 'Отражение' })).toBeTruthy()
  expect(fetcher.mock.calls.some(([url]) => url.includes('/completed?'))).toBe(false)
})

it('остаётся на уроке при сбое, а после сохранения последнего урока возвращает к курсу', async () => {
  let saves = 0
  setup('/courses/5/lessons/30', path => {
    if (path === '/courses/5/lessons/30') return json({ ...lessons[0], completed: false, contents: [] })
    if (path === '/courses/5/lessons/30/completed') return ++saves === 1 ? json({}, 503) : json(null, 201)
    return courseSession(path)
  })
  const finish = await screen.findByRole('button', { name: 'Завершить урок' })
  fireEvent.click(finish)
  expect(await screen.findByText('Не удалось завершить урок. Попробуйте ещё раз.')).toBeTruthy()
  expect(screen.getByRole('heading', { name: 'Линзы' })).toBeTruthy()
  fireEvent.click(finish)
  const backToCourse = await screen.findByRole('button', { name: 'К курсу' })
  expect(screen.getByRole('heading', { name: 'Линзы' })).toBeTruthy()
  fireEvent.click(backToCourse)
  expect(await screen.findByRole('heading', { name: 'Оптика' })).toBeTruthy()
})

it('показывает отдельную страницу для отсутствующего курса', async () => {
  setup('/courses/8', path => path.startsWith('/courses/8') ? json({}, 404) : undefined)
  expect(await screen.findByRole('heading', { name: 'Курс не найден' })).toBeTruthy()
})

it('после регистрации подставляет email и показывает username из профиля', async () => {
  const email = 'anna@example.org'
  const fetcher = setup('/register', (path, options) => {
    if (path === '/auth/register') {
      expect(JSON.parse(String(options.body))).toEqual({ email, username: 'Анна', password: 'test-password' })
      return json(null, 201)
    }
    if (path === '/auth/login') {
      expect(JSON.parse(String(options.body))).toEqual({ email, password: 'test-password' })
      return json({ access_token: 'test-access' })
    }
    if (path === '/auth/me') return json({ id: 1, email })
    if (path === '/profiles/1') return json({ username: 'Анна', bio: null })
  })
  await screen.findByRole('link', { name: 'Войти' })
  fireEvent.change(screen.getByLabelText('Электронная почта'), { target: { value: email } })
  fireEvent.change(screen.getByLabelText('Имя пользователя'), { target: { value: 'Анна' } })
  fireEvent.change(screen.getByLabelText('Пароль'), { target: { value: 'test-password' } })
  fireEvent.click(screen.getByRole('button', { name: 'Зарегистрироваться' }))
  expect(await screen.findByText('Аккаунт создан. Войдите, чтобы продолжить.')).toBeTruthy()
  expect((screen.getByLabelText('Электронная почта') as HTMLInputElement).value).toBe(email)
  expect(screen.queryByLabelText('Имя пользователя')).toBeNull()
  expect((screen.getByLabelText('Пароль') as HTMLInputElement).value).toBe('')
  fireEvent.change(screen.getByLabelText('Пароль'), { target: { value: 'test-password' } })
  fireEvent.click(screen.getByRole('button', { name: 'Войти' }))
  expect(await screen.findByRole('heading', { name: 'Каталог курсов' })).toBeTruthy()
  const loginToast = await screen.findByText('Вы вошли в аккаунт.')
  fireEvent.click(within(loginToast.closest('.toast') as HTMLElement).getByRole('button', { name: 'Закрыть уведомление' }))
  await waitForElementToBeRemoved(loginToast)
  expect(screen.getByText('Аккаунт создан. Войдите, чтобы продолжить.')).toBeTruthy()
  const profile = screen.getByRole('link', { name: 'Профиль' })
  expect(profile.getAttribute('href')).toBe('/profile/1')
  expect(screen.getByRole('link', { name: 'Создать курс' }).nextElementSibling).toBe(profile)
  expect(profile.nextElementSibling).toBe(screen.getByRole('button', { name: 'Выйти' }))
  expect(fetcher).toHaveBeenCalledWith('/api/v1/auth/me', expect.objectContaining({ headers: new Headers({ Authorization: 'Bearer test-access' }) }))
  fireEvent.click(profile)
  const main = screen.getByRole('main')
  expect(await within(main).findByRole('heading', { name: 'Анна' })).toBeTruthy()
  expect(within(main).getByText('О себе:')).toBeTruthy()
  expect(await within(main).findByRole('textbox', { name: 'О себе' })).toHaveProperty('textContent', '')
  expect(await within(main).findByText('Вы пока не записаны ни на один курс.')).toBeTruthy()
  expect(within(main).queryByText(email)).toBeNull()
  expect(within(main).queryByText('Профиль', { exact: true })).toBeNull()
  expect(within(main).queryByText('1', { exact: true })).toBeNull()
  expect(profile.getAttribute('aria-current')).toBe('page')
  expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/auth/me'))).toHaveLength(1)
})

it('сохраняет уведомление при переходе и начинает закрывать через две секунды после показа', async () => {
  setup('/register', path => path === '/auth/register' ? json(null, 201) : undefined)
  await screen.findByRole('link', { name: 'Войти' })
  fireEvent.change(screen.getByLabelText('Электронная почта'), { target: { value: 'anna@example.org' } })
  fireEvent.change(screen.getByLabelText('Имя пользователя'), { target: { value: 'Анна' } })
  fireEvent.change(screen.getByLabelText('Пароль'), { target: { value: 'test-password' } })

  vi.useFakeTimers()
  try {
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Зарегистрироваться' })))
    expect(screen.getByRole('heading', { name: 'Вход' })).toBeTruthy()
    const message = 'Аккаунт создан. Войдите, чтобы продолжить.'
    const toast = screen.getByText(message)

    act(() => vi.advanceTimersByTime(1200))
    await act(async () => fireEvent.click(screen.getByRole('link', { name: '← К каталогу' })))
    expect(screen.getByRole('heading', { name: 'Каталог курсов' })).toBeTruthy()
    expect(screen.getByText(message)).toBe(toast)

    act(() => vi.advanceTimersByTime(799))
    expect(toast.closest('.toast')?.hasAttribute('data-closing')).toBe(false)
    act(() => vi.advanceTimersByTime(1))
    expect(toast.closest('.toast')?.hasAttribute('data-closing')).toBe(true)
    act(() => vi.advanceTimersByTime(240))
    expect(screen.queryByText(message)).toBeNull()
  } finally {
    vi.useRealTimers()
  }
})

it('оставляет каталог доступным во время восстановления и после ошибки сети', async () => {
  let reject!: (reason: Error) => void
  let attempts = 0
  setup('/courses', path => {
    if (path === '/auth/refresh') return ++attempts === 1 ? new Promise<Response>((_, fail) => { reject = fail }) : json({}, 401)
  })
  await screen.findByText('Курсов пока нет.')
  expect(screen.queryByText('Регистрация')).toBeNull()
  reject(new Error('Сеть недоступна'))
  expect(await screen.findByRole('alert')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('link', { name: 'Регистрация' })).toBeTruthy()
})

it('показывает сохранённый навбар при перезагрузке и очищает его после отказа в восстановлении', async () => {
  setup('/', courseSession)
  await screen.findByRole('link', { name: 'Профиль' })
  cleanup()

  let reject!: (error: Error) => void
  let attempts = 0
  setup('/courses/new', path => {
    if (path === '/auth/refresh') {
      return ++attempts === 1 ? new Promise<Response>((_, fail) => { reject = fail }) : json({}, 401)
    }
  })

  expect(screen.getByRole('link', { name: 'Профиль' }).getAttribute('href')).toBe('/profile/1')
  expect(screen.queryByRole('status', { name: 'Проверяем вход' })).toBeNull()
  expect(screen.queryByRole('form', { name: 'Создание курса' })).toBeNull()
  reject(new Error('Сеть недоступна'))
  await screen.findByText('Не удалось проверить вход.')
  expect(screen.getByRole('link', { name: 'Профиль' })).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))

  expect(await screen.findByRole('link', { name: 'Регистрация' })).toBeTruthy()
  expect(screen.queryByRole('link', { name: 'Профиль' })).toBeNull()
  cleanup()
  setup('/', path => path === '/auth/refresh' ? new Promise<Response>(() => {}) : undefined)
  expect(screen.queryByRole('link', { name: 'Профиль' })).toBeNull()
  expect(screen.getByRole('status', { name: 'Проверяем вход' })).toBeTruthy()
})

it('переключает навбар в гостевой режим после повторного 401 от защищённого запроса', async () => {
  let refreshes = 0
  let finishRequest: ((response: Response) => void) | undefined
  setup('/courses/5', (path, options) => {
    if (path === '/auth/refresh') return json({ access_token: String(++refreshes) })
    if (path === '/enrollments/5/total_completed_lessons') {
      if (new Headers(options.headers).get('Authorization') === 'Bearer 1') return json({}, 401)
      return new Promise<Response>(resolve => { finishRequest = resolve })
    }
    return courseSession(path)
  })

  await screen.findByRole('link', { name: 'Профиль' })
  expect(screen.queryByRole('link', { name: 'Регистрация' })).toBeNull()
  await waitFor(() => expect(finishRequest).toBeTypeOf('function'))
  await act(async () => finishRequest?.(json({}, 401)))
  expect(screen.getByRole('link', { name: 'Регистрация' })).toBeTruthy()
  expect(screen.queryByRole('link', { name: 'Профиль' })).toBeNull()
  expect(refreshes).toBe(2)
})

it('один раз обновляет токен после 401 и сохраняет доступ к профилю при сбое выхода', async () => {
  let refreshes = 0
  let logouts = 0
  setup('/', (path, options) => {
    if (path === '/auth/refresh') return json({ access_token: String(++refreshes) })
    if (path === '/auth/me') return new Headers(options.headers).get('Authorization') === 'Bearer 2' ? json({ id: 2, email: 'anna@example.org' }) : json({}, 401)
    if (path === '/auth/logout') return ++logouts === 1 ? json({}, 503) : new Response(null, { status: 204 })
    if (path === '/profiles/2') return json({ username: 'Анна', bio: null })
  })
  fireEvent.click(await screen.findByRole('button', { name: 'Выйти' }))
  expect(await screen.findByText('Не удалось выйти.')).toBeTruthy()
  const profile = screen.getByRole('link', { name: 'Профиль' })
  expect(profile.getAttribute('href')).toBe('/profile/2')
  const navbar = within(screen.getByRole('navigation', { name: 'Основная навигация' }))
  expect(navbar.getByRole('link', { name: 'Создать курс' }).nextElementSibling).toBe(profile)
  expect(profile.nextElementSibling).toBe(screen.getByRole('button', { name: 'Выйти' }))
  fireEvent.click(profile)
  fireEvent.click(screen.getByRole('button', { name: 'Выйти' }))
  expect(await screen.findByRole('link', { name: 'Войти' })).toBeTruthy()
  expect(await screen.findByRole('heading', { name: 'Анна' })).toBeTruthy()
  expect(refreshes).toBe(2)
})

it('показывает гостю профиль и страницы его курсов по прямой ссылке', async () => {
  let previousSignal: AbortSignal | null | undefined
  const cover = 'data:image/jpeg;base64,Y292ZXI='
  const fetcher = setup('/profile/1?page=2', (path, options) => {
    if (path === '/profiles/1') return json({ username: 'Анна', bio: 'Изучаю Python.' })
    if (path === '/enrollments/1?page=2') {
      previousSignal = options.signal
      expect(new Headers(options.headers).has('Authorization')).toBe(false)
      return json({ courses: [{ id: 5, title: 'Python', cover, total_lessons: 4, lessons_completed: 3 }], total: 11, page: 2, limit: 10, pages: 2 })
    }
    if (path === '/enrollments/1?page=1') {
      return json({ courses: [{ id: 8, title: 'Алгебра', cover, total_lessons: 0, lessons_completed: 0 }], total: 11, page: 1, limit: 10, pages: 2 })
    }
  })
  expect(await screen.findByRole('link', { name: 'Войти' })).toBeTruthy()
  expect(await screen.findByRole('heading', { name: 'Анна' })).toBeTruthy()
  expect(screen.getByText('О себе:').parentElement?.textContent).toBe('О себе: Изучаю Python.')
  expect(screen.getByText('Изучаю Python.')).toBeTruthy()
  expect(screen.queryByText('здесь могла бы быть ваша реклама')).toBeNull()
  expect(screen.queryByRole('textbox')).toBeNull()
  expect(fetcher).toHaveBeenCalledWith('/api/v1/profiles/1', expect.objectContaining({ signal: expect.any(AbortSignal) }))
  const courses = screen.getByRole('region', { name: 'Курсы пользователя' })
  const card = await within(courses).findByRole('link', { name: 'Python' })
  expect(card.getAttribute('href')).toBe('/courses/5')
  expect(card.querySelector('img')?.getAttribute('src')).toBe(cover)
  const progress = within(card).getByRole('progressbar', { name: 'Прогресс курса «Python»', value: { now: 3, max: 4 } })
  expect(within(progress).getByText('3/4')).toBeTruthy()
  expect(within(courses).getByText('Страница 2 из 2')).toBeTruthy()
  fireEvent.click(within(courses).getByRole('link', { name: '← Назад' }))
  expect(await within(courses).findByRole('link', { name: 'Алгебра' })).toBeTruthy()
  expect(within(courses).getByText('0/0')).toBeTruthy()
  expect(within(courses).queryByRole('link', { name: 'Python' })).toBeNull()
  expect(previousSignal?.aborted).toBe(true)
  expect(fetcher.mock.calls.filter(([url]) => url === '/api/v1/profiles/1')).toHaveLength(1)
})

it('повторяет загрузку курсов профиля после ошибки и показывает пустой список', async () => {
  let attempts = 0
  const fetcher = setup('/profile/2', path => {
    if (path === '/profiles/2') return json({ username: 'Иван', bio: null })
    if (path === '/enrollments/2?page=1' && ++attempts === 1) return json({}, 503)
  })

  const courses = await screen.findByRole('region', { name: 'Курсы пользователя' })
  expect(await within(courses).findByText('Не удалось загрузить курсы.')).toBeTruthy()
  expect(screen.getByRole('heading', { name: 'Иван' })).toBeTruthy()
  fireEvent.click(within(courses).getByRole('button', { name: 'Повторить' }))
  expect(await within(courses).findByText('У пользователя пока нет курсов.')).toBeTruthy()
  expect(fetcher.mock.calls.filter(([url]) => url === '/api/v1/profiles/2')).toHaveLength(1)
})

it('загружает чужой профиль и отменяет его запрос при переходе к своему', async () => {
  let previousSignal: AbortSignal | null | undefined
  setup('/profile/2', (path, options) => {
    if (path === '/profiles/2') {
      previousSignal = options.signal
      return new Promise<Response>(() => {})
    }
    if (path === '/profiles/1') return json({ username: 'Анна', bio: null })
    return courseSession(path)
  })
  const ownProfile = await screen.findByRole('link', { name: 'Профиль' })
  fireEvent.click(ownProfile)
  expect(await screen.findByRole('heading', { name: 'Анна' })).toBeTruthy()
  expect(previousSignal?.aborted).toBe(true)
})

it('различает сбой загрузки и отсутствие профиля и повторяет запрос', async () => {
  let attempts = 0
  setup('/profile/2', path => {
    if (path === '/profiles/2') {
      attempts++
      if (attempts === 1) return json({}, 503)
      if (attempts === 2) return json({}, 404)
      return json({ username: 'Иван', bio: null })
    }
  })
  expect(await screen.findByText('Не удалось загрузить профиль.')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('heading', { name: 'Профиль не найден' })).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('heading', { name: 'Иван' })).toBeTruthy()
})

it('показывает редактор только владельцу профиля', async () => {
  setup('/profile/2', path => {
    if (path === '/profiles/2') return json({ username: 'Иван', bio: null })
    if (path === '/profiles/1') return json({ username: 'Анна', bio: null })
    return courseSession(path)
  })
  expect(await screen.findByRole('heading', { name: 'Иван' })).toBeTruthy()
  const ownProfile = await screen.findByRole('link', { name: 'Профиль' })
  expect(screen.queryByRole('textbox')).toBeNull()
  fireEvent.click(ownProfile)
  expect(await screen.findByRole('textbox', { name: 'Имя пользователя' })).toHaveProperty('textContent', 'Анна')
  expect(screen.getByRole('textbox', { name: 'О себе' }).getAttribute('contenteditable')).toBe('plaintext-only')
  expect(screen.queryByRole('button', { name: 'Сохранить' })).toBeNull()
})

it('сохраняет изменённые поля своего профиля через PATCH и подставляет ответ сервера', async () => {
  let attempts = 0
  setup('/profile/1', (path, options) => {
    if (path === '/profiles/1') return json({ username: 'Анна', bio: 'Изучаю Python.' })
    if (path === '/profiles') {
      expect(options.method).toBe('PATCH')
      expect(new Headers(options.headers).get('Authorization')).toBe('Bearer course-token')
      expect(JSON.parse(String(options.body))).toEqual({ bio: null })
      return ++attempts === 1 ? json({ message: 'Произошла ошибка при обновлении профиля' }, 400)
        : json({ username: 'Анна', bio: null })
    }
    return courseSession(path)
  })

  const username = await screen.findByRole('textbox', { name: 'Имя пользователя' })
  const bio = screen.getByRole('textbox', { name: 'О себе' })
  expect(username.textContent).toBe('Анна')
  expect(bio.textContent).toBe('Изучаю Python.')
  username.textContent = 'Другое имя'
  fireEvent.input(username)
  fireEvent.click(screen.getByRole('button', { name: 'Отмена' }))
  expect(attempts).toBe(0)
  expect(username.textContent).toBe('Анна')

  expect(screen.queryByRole('button', { name: 'Сохранить' })).toBeNull()
  bio.textContent = 'а'.repeat(129)
  fireEvent.input(bio)
  expect(screen.getByText('Описание должно содержать не более 128 символов.')).toBeTruthy()
  const save = screen.getByRole('button', { name: 'Сохранить' }) as HTMLButtonElement
  expect(save.disabled).toBe(true)
  bio.textContent = ''
  fireEvent.input(bio)
  fireEvent.click(save)
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Произошла ошибка при обновлении профиля')
  expect(bio.textContent).toBe('')
  fireEvent.click(save)
  expect(await screen.findByRole('textbox', { name: 'О себе' })).toHaveProperty('textContent', '')
  expect(await screen.findByRole('textbox', { name: 'О себе' })).toBe(bio)
  expect(attempts).toBe(2)
})
