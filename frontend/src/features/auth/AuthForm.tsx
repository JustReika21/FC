import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { errorMessage, post, request } from '../../shared/api/client'
import { useAuth } from './AuthProvider'

export function AuthForm({ register = false }: { register?: boolean }) {
  const { state } = useLocation()
  const navigate = useNavigate()
  const { login, session } = useAuth()
  const [name, setName] = useState<string>(state?.registeredName ?? '')
  const [password, setPassword] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const title = register ? 'Регистрация' : 'Вход'

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (pending) return
    setPending(true)
    setError('')
    try {
      if (register) {
        await request('/auth/register', post({ name, password }))
        navigate('/login', { replace: true, state: { registeredName: name } })
      } else {
        await login({ name, password })
        navigate('/', { replace: true })
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return <main className="container account-page">
    <Link className="glass-button back" to="/">← К каталогу</Link>
    <section className="glass-panel form-panel" aria-labelledby="account-title">
      <h1 id="account-title">{title}</h1>
      {!register && state?.registeredName && <p className="form-message" role="status">Аккаунт создан. Войдите, чтобы продолжить.</p>}
      <form onSubmit={submit}>
        <label>Имя пользователя<input className="field" required autoComplete="username" value={name} onChange={e => setName(e.target.value)} /></label>
        <label>Пароль<input className="field" required type="password" autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} /></label>
        {error && <p className="form-message" role="alert">{error}</p>}
        <button type="submit" disabled={pending || session.status === 'loading'}>{register ? 'Зарегистрироваться' : 'Войти'}</button>
      </form>
      <div className="form-footer"><Link to={register ? '/login' : '/register'}>{register ? 'Уже есть аккаунт? Войти' : 'Создать аккаунт'}</Link></div>
    </section>
  </main>
}
