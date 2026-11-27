import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { ApiError, post, request } from '../../shared/api/client'

type SessionRequestOptions = Pick<RequestInit, 'method' | 'signal' | 'headers' | 'body'>
export type SessionRequest = <T>(path: string, options?: SessionRequestOptions) => Promise<T>
type Session = { status: 'loading' | 'guest' | 'error' } | { status: 'authenticated'; userId: number; name: string; request: SessionRequest }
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
  const generation = useRef(Symbol())

  const identify = useCallback(async (accessToken: string, version: symbol) => {
    if (generation.current !== version) return
    const authenticatedRequest: SessionRequest = async <T,>(path: string, options: SessionRequestOptions = {}) => {
      const { signal } = options
      const send = () => {
        const headers = new Headers(options.headers)
        headers.set('Authorization', `Bearer ${accessToken}`)
        return request<T>(path, { ...options, headers })
      }
      try {
        return await send()
      } catch (error) {
        if (!(error instanceof ApiError && error.status === 401) || generation.current !== version || signal?.aborted) throw error
        const renewed = await request<Token>('/auth/refresh', { ...post(), signal }).catch(cause => {
          if (generation.current === version && cause instanceof ApiError && [401, 404].includes(cause.status)) {
            setSession({ status: 'guest' })
          }
          throw cause
        })
        if (generation.current !== version || signal?.aborted) throw error
        accessToken = renewed.access_token
        return send()
      }
    }
    const user = await authenticatedRequest<{ id: number; name: string }>('/auth/me')
    if (generation.current === version) setSession({ status: 'authenticated', userId: user.id, name: user.name, request: authenticatedRequest })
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
    setSession({ status: 'guest' })
  }

  return <AuthContext.Provider value={{ session, restore, login, logout }}>{children}</AuthContext.Provider>
}
