import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { ApiError, post, request } from '../../shared/api/client'

type SessionRequestOptions = Pick<RequestInit, 'method' | 'signal' | 'headers' | 'body'>
export type SessionRequest = <T>(path: string, options?: SessionRequestOptions) => Promise<T>
type Session = { status: 'loading' | 'guest' | 'error' } | { status: 'authenticated'; userId: number; request: SessionRequest }
type Credentials = { email: string; password: string }
type Token = { access_token: string }
type Auth = {
  session: Session
  navbarUserId: number | null
  restore: () => void
  login: (credentials: Credentials) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<Auth | null>(null)
const navbarStorageKey = 'fc:navbar-user'

function readNavbarUser() {
  try {
    const userId = Number(window.sessionStorage.getItem(navbarStorageKey))
    return Number.isSafeInteger(userId) && userId > 0 ? userId : null
  } catch {
    return null
  }
}

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('Требуется AuthProvider')
  return auth
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session>({ status: 'loading' })
  const [navbarUserId, setNavbarUserId] = useState(readNavbarUser)
  const generation = useRef(Symbol())

  const rememberNavbarUser = useCallback((userId: number | null) => {
    setNavbarUserId(userId)
    try {
      if (userId === null) window.sessionStorage.removeItem(navbarStorageKey)
      else window.sessionStorage.setItem(navbarStorageKey, String(userId))
    } catch {
      // Навбар продолжает работать, если хранилище вкладки недоступно.
    }
  }, [])

  const clearSession = useCallback(() => {
    generation.current = Symbol()
    rememberNavbarUser(null)
    setSession({ status: 'guest' })
  }, [rememberNavbarUser])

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
          if (generation.current === version && !signal?.aborted && cause instanceof ApiError && [401, 404].includes(cause.status)) {
            clearSession()
          }
          throw cause
        })
        if (generation.current !== version || signal?.aborted) throw error
        accessToken = renewed.access_token
        return send().catch(cause => {
          if (generation.current === version && !signal?.aborted && cause instanceof ApiError && cause.status === 401) {
            clearSession()
          }
          throw cause
        })
      }
    }
    const user = await authenticatedRequest<{ id: number; email: string }>('/auth/me')
    if (generation.current === version) {
      rememberNavbarUser(user.id)
      setSession({ status: 'authenticated', userId: user.id, request: authenticatedRequest })
    }
  }, [clearSession, rememberNavbarUser])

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
      if (expired) clearSession()
      else setSession({ status: 'error' })
    }
  }, [clearSession, identify])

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
    clearSession()
  }

  return <AuthContext.Provider value={{ session, navbarUserId, restore, login, logout }}>{children}</AuthContext.Provider>
}
