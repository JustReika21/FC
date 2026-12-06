import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { errorMessage, post, request } from '../../shared/api/client'
import { useToast } from '../../shared/toast/useToast'
import { useAuth } from './AuthProvider'
import { LoadingButtonLabel } from '../../shared/ui/LoadingRing'

export function AuthForm({ register = false }: { register?: boolean }) {
  const { state } = useLocation()
  const navigate = useNavigate()
  const showToast = useToast()
  const { login, session } = useAuth()
  const [email, setEmail] = useState<string>(state?.registeredEmail ?? '')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const title = register ? 'Регистрация' : 'Вход'

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (pending) return
    setPending(true)
    setError('')
    const credentials = { email: email.trim(), password }
    try {
      if (register) {
        await request('/auth/register', post({ ...credentials, username }))
        showToast('Аккаунт создан. Войдите, чтобы продолжить.')
        navigate('/login', { replace: true, state: { registeredEmail: credentials.email } })
      } else {
        await login(credentials)
        showToast('Вы вошли в аккаунт.')
        navigate('/courses', { replace: true })
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return <main className="container account-page">
    <Link className="glass-button back" to="/courses">← К каталогу</Link>
    <section className="glass-card form-panel" aria-labelledby="account-title">
      <h1 id="account-title">{title}</h1>
      <form onSubmit={submit}>
        <label>Электронная почта<input className="field" required type={register ? 'email' : 'text'} inputMode="email" autoComplete={register ? 'email' : 'username'} value={email} onChange={e => setEmail(e.target.value)} /></label>
        {register && <label>Имя пользователя<input className="field" required autoComplete="username" minLength={2} maxLength={64} value={username} onChange={e => setUsername(e.target.value)} /></label>}
        <label>Пароль<input className="field" required type="password" autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} /></label>
        {error && <p className="form-message" role="alert">{error}</p>}
        <button type="submit" disabled={pending || session.status === 'loading'} aria-busy={pending}>
          <LoadingButtonLabel pending={pending}>{register ? 'Зарегистрироваться' : 'Войти'}</LoadingButtonLabel>
        </button>
      </form>
      <div className="form-footer"><Link to={register ? '/login' : '/register'}>{register ? 'Уже есть аккаунт? Войти' : 'Создать аккаунт'}</Link></div>
    </section>
  </main>
}
