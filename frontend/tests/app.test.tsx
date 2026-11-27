import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import { App } from '../src/app/App'

type Handler = (path: string, options: RequestInit) => Response | Promise<Response> | undefined
const json = (value: unknown, status = 200) => Response.json(value, { status })
const emptyCatalog = { courses: [], page: 1, pages: 0, total: 0 }

function setup(path: string, handler: Handler) {
  const fetcher = vi.fn(async (url: string, options: RequestInit) => {
    const result = await handler(url.replace('/api/v1', ''), options)
    if (result) return result
    if (url === '/api/v1/auth/refresh') return json({}, 404)
    if (url === '/api/v1/courses?page=1') return json(emptyCatalog)
    throw new Error('Неожиданный запрос ' + url)
  })
  vi.stubGlobal('fetch', fetcher)
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
  return fetcher
}

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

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

it('сортирует уроки по позиции', async () => {
  setup('/courses/5', path => {
    if (path === '/courses/5') return json({ title: 'Курс' })
    if (path.endsWith('/lessons')) return json([{ id: 2, position: 3, title: 'Практика' }, { id: 1, position: 1, title: 'Введение' }])
  })
  expect((await screen.findAllByRole('listitem')).map(li => li.textContent)).toEqual(['Введение', 'Практика'])
})

it('показывает отдельную страницу для отсутствующего курса', async () => {
  setup('/courses/8', path => path.startsWith('/courses/8') ? json({}, 404) : undefined)
  expect(await screen.findByRole('heading', { name: 'Курс не найден' })).toBeTruthy()
})

it('после регистрации подставляет имя и входит с новым токеном', async () => {
  const fetcher = setup('/register', path => {
    if (path === '/auth/register') return json(null, 201)
    if (path === '/auth/login') return json({ access_token: 'test-access' })
    if (path === '/auth/me') return json({ name: 'Анна' })
  })
  await screen.findByRole('link', { name: 'Войти' })
  fireEvent.change(screen.getByLabelText('Имя пользователя'), { target: { value: 'Анна' } })
  fireEvent.change(screen.getByLabelText('Пароль'), { target: { value: 'test-password' } })
  fireEvent.click(screen.getByRole('button', { name: 'Зарегистрироваться' }))
  expect(await screen.findByText('Аккаунт создан. Войдите, чтобы продолжить.')).toBeTruthy()
  expect((screen.getByLabelText('Имя пользователя') as HTMLInputElement).value).toBe('Анна')
  expect((screen.getByLabelText('Пароль') as HTMLInputElement).value).toBe('')
  fireEvent.change(screen.getByLabelText('Пароль'), { target: { value: 'test-password' } })
  fireEvent.click(screen.getByRole('button', { name: 'Войти' }))
  expect(await screen.findByRole('heading', { name: 'Каталог курсов' })).toBeTruthy()
  const profile = screen.getByRole('link', { name: 'Профиль' })
  expect(profile.getAttribute('href')).toBe('#')
  expect(screen.getByRole('link', { name: 'Курсы' }).nextElementSibling).toBe(profile)
  expect(profile.nextElementSibling).toBe(screen.getByRole('button', { name: 'Выйти' }))
  expect(fetcher).toHaveBeenCalledWith('/api/v1/auth/me', expect.objectContaining({ headers: { Authorization: 'Bearer test-access' } }))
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
    if (path === '/auth/me') return new Headers(options.headers).get('Authorization') === 'Bearer 2' ? json({ name: 'Анна' }) : json({}, 401)
    if (path === '/auth/logout') return ++logouts === 1 ? json({}, 503) : new Response(null, { status: 204 })
  })
  fireEvent.click(await screen.findByRole('button', { name: 'Выйти' }))
  expect(await screen.findByText('Не удалось выйти.')).toBeTruthy()
  const profile = screen.getByRole('link', { name: 'Профиль' })
  expect(profile.getAttribute('href')).toBe('#')
  expect(screen.getByRole('link', { name: 'Курсы' }).nextElementSibling).toBe(profile)
  expect(profile.nextElementSibling).toBe(screen.getByRole('button', { name: 'Выйти' }))
  fireEvent.click(screen.getByRole('button', { name: 'Выйти' }))
  expect(await within(screen.getByRole('navigation')).findByRole('link', { name: 'Войти' })).toBeTruthy()
  expect(refreshes).toBe(2)
})
