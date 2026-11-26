import { useState } from 'react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../features/auth/AuthProvider'
import { AuthForm } from '../features/auth/AuthForm'
import { CatalogPage, CoursePage } from '../features/courses/Courses'

function Navbar() {
  const { session, logout, restore } = useAuth()
  const [pending, setPending] = useState(false)
  const [failed, setFailed] = useState(false)
  async function signOut() {
    setPending(true)
    setFailed(false)
    try { await logout() } catch { setFailed(true) } finally { setPending(false) }
  }
  return <header className="bar"><nav className="bar-inner" aria-label="Основная навигация">
    <Link to="/" className="brand"><i aria-hidden="true" className="book" />Курсы</Link>
    <div className="actions">
      {session.status === 'loading' && <span role="status">Проверяем вход…</span>}
      {session.status === 'error' && <><span role="alert">Не удалось проверить вход.</span><button onClick={restore}>Повторить</button></>}
      {session.status === 'guest' && <><Link to="/register">Регистрация</Link><Link className="primary" to="/login">Войти</Link></>}
      {session.status === 'authenticated' && <>
        <span className="username">{session.name}</span>
        {failed && <span role="alert">Не удалось выйти.</span>}
        <button disabled={pending} onClick={signOut}>Выйти</button>
      </>}
    </div>
  </nav></header>
}

function AccountPage({ register = false }: { register?: boolean }) {
  const { session } = useAuth()
  return session.status === 'authenticated' ? <Navigate to="/" replace /> : <AuthForm key={String(register)} register={register} />
}

export function App() {
  return <AuthProvider><Navbar /><Routes>
    <Route path="/" element={<CatalogPage />} />
    <Route path="/courses/:courseId" element={<CoursePage />} />
    <Route path="/login" element={<AccountPage />} />
    <Route path="/register" element={<AccountPage register />} />
    <Route path="*" element={<main className="container"><h1>Страница не найдена</h1><Link to="/">К каталогу курсов</Link></main>} />
  </Routes></AuthProvider>
}
