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

  return <main className="form-panel">
    <Link className="back" to="/">← К каталогу</Link>
    <h1>{title}</h1>
    {!register && state?.registeredName && <p role="status">Аккаунт создан. Войдите, чтобы продолжить.</p>}
    <form onSubmit={submit}>
      <label>Имя пользователя<input required autoComplete="username" value={name} onChange={e => setName(e.target.value)} /></label>
      <label>Пароль<input required type="password" autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} /></label>
      {error && <p role="alert">{error}</p>}
      <button className="primary" disabled={pending || session.status === 'loading'}>{register ? 'Зарегистрироваться' : 'Войти'}</button>
    </form>
    <Link to={register ? '/login' : '/register'}>{register ? 'Уже есть аккаунт? Войти' : 'Создать аккаунт'}</Link>
  </main>
}
