import { useState } from 'react'
import { Link, Navigate, NavLink, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../features/auth/AuthProvider'
import { AuthForm } from '../features/auth/AuthForm'
import { CatalogPage, CoursePage } from '../features/courses/Courses'
import { CreateCoursePage } from '../features/courses/CreateCoursePage'
import { EditCoursePage } from '../features/courses/EditCoursePage'
import { CreateLessonPage } from '../features/lessons/CreateLessonPage'
import { EditLessonPage } from '../features/lessons/EditLessonPage'
import { EditLessonTestCasesPage } from '../features/lessons/EditLessonTestCasesPage'
import { LessonPage } from '../features/lessons/LessonPage'
import { ProfilePage } from '../features/profile/ProfilePage'
import { ToastProvider, ToastViewport } from '../shared/toast/ToastProvider'
import { useToast } from '../shared/toast/useToast'

function Navbar() {
  const { session, logout, restore } = useAuth()
  const showToast = useToast()
  const [pending, setPending] = useState(false)
  const [failed, setFailed] = useState(false)
  async function signOut() {
    setPending(true)
    setFailed(false)
    try {
      await logout()
      showToast('Вы вышли из аккаунта.')
    } catch {
      setFailed(true)
    } finally {
      setPending(false)
    }
  }
  return <header className="bar"><nav className="bar-inner" aria-label="Основная навигация">
    <Link to="/" className="glass-button brand"><img src="/favicon.svg" alt="" width="36" height="36" />FC</Link>
    <div className="actions">
      {session.status === 'authenticated' && failed && <span role="alert">Не удалось выйти.</span>}
      <NavLink className="glass-button" to="/" end>Курсы</NavLink>
      {session.status === 'loading' && <span className="loading" role="status">Проверяем вход…</span>}
      {session.status === 'error' && <><span role="alert">Не удалось проверить вход.</span><button onClick={restore}>Повторить</button></>}
      {session.status === 'guest' && <><NavLink className="glass-button" to="/register">Регистрация</NavLink><NavLink className="glass-button" to="/login">Войти</NavLink></>}
      {session.status === 'authenticated' && <>
        <NavLink className="glass-button" to="/courses/new">Создать курс</NavLink>
        <NavLink className="glass-button" to={`/profile/${session.userId}`}>Профиль</NavLink>
        <button disabled={pending} onClick={signOut}>Выйти</button>
      </>}
    </div>
  </nav><ToastViewport /></header>
}

function AccountPage({ register = false }: { register?: boolean }) {
  const { session } = useAuth()
  return session.status === 'authenticated' ? <Navigate to="/" replace /> : <AuthForm key={String(register)} register={register} />
}

export function App() {
  return <ToastProvider><AuthProvider><Navbar /><Routes>
    <Route path="/" element={<CatalogPage />} />
    <Route path="/courses/new" element={<CreateCoursePage />} />
    <Route path="/courses/:courseId" element={<CoursePage />} />
    <Route path="/courses/:courseId/edit/" element={<EditCoursePage />} />
    <Route path="/courses/:courseId/lessons/new" element={<CreateLessonPage />} />
    <Route path="/courses/:courseId/lessons/:lessonId/edit" element={<EditLessonPage />} />
    <Route path="/courses/:courseId/lessons/:lessonId/contents/:contentId/edit" element={<EditLessonTestCasesPage />} />
    <Route path="/courses/:courseId/lessons/:lessonId" element={<LessonPage />} />
    <Route path="/profile/:userId" element={<ProfilePage />} />
    <Route path="/login" element={<AccountPage />} />
    <Route path="/register" element={<AccountPage register />} />
    <Route path="*" element={<main className="container"><section className="missing">
      <h1>Страница не найдена</h1><Link className="glass-button back" to="/">← К каталогу курсов</Link>
    </section></main>} />
  </Routes></AuthProvider></ToastProvider>
}
