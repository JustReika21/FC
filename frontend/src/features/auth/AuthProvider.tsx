import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { ApiError, post, request } from '../../shared/api/client'

type Session = { status: 'loading' | 'guest' | 'error' } | { status: 'authenticated'; name: string }
type Credentials = { name: string; password: string }
type Token = { access_token: string }
type Auth = {
  session: Session
  restore: () => void
  login: (credentials: Credentials) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<Auth | null>(null)

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('Требуется AuthProvider')
  return auth
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session>({ status: 'loading' })
  const token = useRef<string | null>(null)
  const generation = useRef(Symbol())

  const identify = useCallback(async (accessToken: string, version: symbol) => {
    if (generation.current !== version) return
    token.current = accessToken
    const me = () => request<{ name: string }>('/auth/me', {
      headers: { Authorization: `Bearer ${token.current}` },
    })
    let user
    try {
      user = await me()
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) throw error
      if (generation.current !== version) return
      const renewed = await request<Token>('/auth/refresh', post())
      if (generation.current !== version) return
      token.current = renewed.access_token
      user = await me()
    }
    if (generation.current === version) setSession({ status: 'authenticated', name: user.name })
  }, [])

  const restore = useCallback(async () => {
    const version = Symbol()
    generation.current = version
    setSession({ status: 'loading' })
    try {
      const result = await request<Token>('/auth/refresh', post())
      await identify(result.access_token, version)
    } catch (error) {
      if (generation.current !== version) return
      token.current = null
      const expired = error instanceof ApiError && [401, 404].includes(error.status)
      setSession({ status: expired ? 'guest' : 'error' })
    }
  }, [identify])

  useEffect(() => {
    void restore()
    return () => { generation.current = Symbol() }
  }, [restore])

  async function login(credentials: Credentials) {
    const version = Symbol()
    generation.current = version
    const result = await request<Token>('/auth/login', post(credentials))
    try {
      await identify(result.access_token, version)
    } catch (error) {
      if (generation.current === version) setSession({ status: 'error' })
      throw error
    }
  }

  async function logout() {
    await request<void>('/auth/logout', post())
    generation.current = Symbol()
    token.current = null
    setSession({ status: 'guest' })
  }

  return <AuthContext.Provider value={{ session, restore, login, logout }}>{children}</AuthContext.Provider>
}
