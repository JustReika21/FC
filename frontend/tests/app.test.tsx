import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import { App } from '../src/app/App'
import defaultCover from '../src/features/courses/assets/default.jpg'

type Handler = (path: string, options: RequestInit) => Response | Promise<Response> | undefined
const json = (value: unknown, status = 200) => Response.json(value, { status })
const emptyCatalog = { courses: [], page: 1, pages: 0, total: 0 }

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

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

it('показывает обложки из каталога и подставляет стандартную при ошибке', async () => {
  const cover = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZsAAAAASUVORK5CYII='
  setup('/', path => {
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
  setup('/?page=2', (path, options) => {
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
  expect(screen.getByRole('link', { name: '← Назад' }).getAttribute('href')).toBe('/?page=2')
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
}

it('показывает автору ссылку на редактор и проверяет владельца после перехода', async () => {
  const fetcher = setup('/courses/5', path => {
    if (path === '/courses/5') return json({ id: 5, title: 'Оптика', author_id: 1 })
    if (path === '/courses/5/lessons') return json([])
    if (path === '/courses/5/is_owner?user_id=1') return json(true)
    return courseSession(path)
  })

  const edit = await screen.findByRole('link', { name: 'Редактировать' })
  expect(edit.getAttribute('href')).toBe('/courses/5/edit/')
  expect(fetcher.mock.calls.some(([url]) => url.includes('/is_owner'))).toBe(false)
  fireEvent.click(edit)
  expect(await screen.findByText('Редактор курса пока в разработке.')).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith('/api/v1/courses/5/is_owner?user_id=1', expect.objectContaining({
    signal: expect.any(AbortSignal),
  }))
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
    if (path === '/courses/5/is_owner?user_id=1') return ++attempts === 1 ? json({}, 503) : json(false)
    return courseSession(path)
  })

  expect(await screen.findByText('Не удалось проверить право на редактирование.')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить проверку' }))
  expect(await screen.findByText('Редактировать курс может только его автор.')).toBeTruthy()
  expect(screen.queryByText('Редактор курса пока в разработке.')).toBeNull()
})

it('предлагает гостю войти при прямом переходе в редактор', async () => {
  const fetcher = setup('/courses/5/edit/', () => undefined)
  expect(await screen.findByText('Войдите', { selector: 'main a' })).toHaveProperty('pathname', '/login')
  expect(fetcher.mock.calls.some(([url]) => url.includes('/is_owner'))).toBe(false)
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
    if (path === '/lessons/20?course_id=5') return json({ ...lessons[2], contents: [] })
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
  for (const url of ['/enrollments/5/total_completed_lessons', '/lessons/20?course_id=5']) {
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
  if (status === 200) expect(links[0].getAttribute('href')).toBe('/courses/5/lessons/10')
})

it('оставляет уроки без ссылок при сбое счётчика и повторяет проверку', async () => {
  let attempts = 0
  setup('/courses/5', path => {
    if (path === '/enrollments/5/total_completed_lessons') return ++attempts === 1 ? json({}, 503) : json(1)
    return courseSession(path)
  })
  await screen.findByText('Не удалось проверить доступ к урокам.')
  expect(within(screen.getByRole('list')).queryByRole('link')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('link', { name: /Отражение/ })).toBeTruthy()
})

it('проверяет доступ при прямом переходе к закрытому уроку', async () => {
  setup('/courses/5/lessons/30', path => path === '/lessons/30?course_id=5' ? json({}, 403) : courseSession(path))
  expect(await screen.findByRole('heading', { name: 'Урок недоступен' })).toBeTruthy()
})

it('показывает материалы по порядку, отмечает урок пройденным и открывает следующий', async () => {
  const fetcher = setup('/courses/5/lessons/10', path => {
    if (path === '/lessons/10?course_id=5') return json({
      ...lessons[1],
      contents: [
        { id: 7, type: 'python', position: 2, content: 'Выведите число 1.', default_code: 'print(1)' },
        { id: 6, type: 'text', position: 1, content: 'Теория о свете' },
      ],
    })
    if (path === '/enrollments/5/total_completed_lessons') return json(0)
    if (path === '/lessons/10/completed?course_id=5') return json(null, 201)
    if (path === '/lessons/20?course_id=5') return json({ ...lessons[2], contents: [] })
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
  const next = await screen.findByRole('button', { name: 'Далее →' })
  expect(screen.queryByRole('link', { name: '← Назад' })).toBeNull()
  fireEvent.click(next)
  expect(await screen.findByRole('heading', { name: 'Отражение' })).toBeTruthy()
  expect(fetcher).toHaveBeenCalledWith('/api/v1/lessons/10/completed?course_id=5', expect.objectContaining({
    method: 'POST',
    headers: new Headers({ Authorization: 'Bearer course-token' }),
  }))
})

it('форматирует Markdown только в текстовых блоках урока', async () => {
  setup('/courses/5/lessons/10', path => {
    if (path === '/lessons/10?course_id=5') return json({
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
            '```python\nprint("__Свет__")\n```',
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
        { id: 7, type: 'python', position: 2, content: '**Решите задачу.**' },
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
  expect(screen.getByText('print("__Свет__")').closest('pre')).toBeTruthy()
  expect(screen.getByText('# Строка без заголовка').tagName).toBe('P')
  expect(screen.getByText('**без жирного**').tagName).toBe('P')
  expect(screen.getByText('__без форматирования__').tagName).toBe('P')
  expect(screen.getByText('# __Lorem Ipsum is simply dummy__').tagName).toBe('P')
  expect(screen.getByText('```без блока кода```').tagName).toBe('P')
  expect(screen.getByText('Обратная косая черта: \\').tagName).toBe('P')
  expect(screen.getByText('Это обычный текст.').querySelector('mark')).toBeNull()
  expect(screen.queryByRole('img', { name: 'Иллюстрация' })).toBeNull()
  expect(within(screen.getByRole('figure')).getByText('**Решите задачу.**')).toBeTruthy()
})

it('возвращается к ближайшему предыдущему уроку без отметки о прохождении', async () => {
  const fetcher = setup('/courses/5/lessons/30', path => {
    if (path === '/lessons/30?course_id=5') return json({ ...lessons[0], contents: [] })
    if (path === '/lessons/20?course_id=5') return json({ ...lessons[2], contents: [] })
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
    if (path === '/lessons/30?course_id=5') return json({ ...lessons[0], contents: [] })
    if (path === '/enrollments/5/total_completed_lessons') return json(saves === 2 ? 3 : 2)
    if (path === '/lessons/30/completed?course_id=5') return ++saves === 1 ? json({}, 503) : json(null, 201)
    return courseSession(path)
  })
  const finish = await screen.findByRole('button', { name: 'Завершить урок' })
  fireEvent.click(finish)
  expect(await screen.findByText('Не удалось завершить урок. Попробуйте ещё раз.')).toBeTruthy()
  expect(screen.getByRole('heading', { name: 'Линзы' })).toBeTruthy()
  fireEvent.click(finish)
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

it('оставляет каталог доступным во время восстановления и после ошибки сети', async () => {
  let reject!: (reason: Error) => void
  let attempts = 0
  setup('/', path => {
    if (path === '/auth/refresh') return ++attempts === 1 ? new Promise<Response>((_, fail) => { reject = fail }) : json({}, 401)
  })
  await screen.findByText('Курсов пока нет.')
  expect(screen.queryByText('Регистрация')).toBeNull()
  reject(new Error('Сеть недоступна'))
  expect(await screen.findByRole('alert')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить' }))
  expect(await screen.findByRole('link', { name: 'Регистрация' })).toBeTruthy()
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
  expect(screen.getByRole('link', { name: 'Создать курс' }).nextElementSibling).toBe(profile)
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
