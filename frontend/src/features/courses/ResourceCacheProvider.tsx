import { createContext, useState, type ReactNode } from 'react'

type CachedResponse = { data: unknown; expiresAt: number }
type Scope = { entries: Map<string, CachedResponse>; revision: number }
const cacheLifetime = 5 * 60 * 1000
const cacheLimit = 12

class Responses {
  private readonly scopes = new WeakMap<object, Scope>()

  private getScope(key: object) {
    let scope = this.scopes.get(key)
    if (!scope) {
      scope = { entries: new Map(), revision: 0 }
      this.scopes.set(key, scope)
    }
    return scope
  }

  read(key: object, path: string) {
    const entry = this.scopes.get(key)?.entries.get(path)
    return entry && entry.expiresAt > Date.now() ? entry : undefined
  }

  revision(key: object) {
    return this.scopes.get(key)?.revision ?? 0
  }

  write(key: object, path: string, data: unknown) {
    const { entries } = this.getScope(key)
    entries.delete(path)
    entries.set(path, { data, expiresAt: Date.now() + cacheLifetime })
    const oldest = entries.keys().next()
    if (entries.size > cacheLimit && !oldest.done) entries.delete(oldest.value)
  }

  forget(key: object, path: string) {
    const { entries } = this.getScope(key)
    entries.delete(path)
  }

  invalidate(key: object, path: string) {
    const scope = this.getScope(key)
    scope.revision++
    for (const entry of scope.entries.keys()) {
      if (entry === path || entry.startsWith(`${path}?`)) scope.entries.delete(entry)
    }
  }
}

export const ResourceCache = createContext<Responses | null>(null)

export function ResourceCacheProvider({ children }: { children: ReactNode }) {
  const [cache] = useState(() => new Responses())
  return <ResourceCache.Provider value={cache}>{children}</ResourceCache.Provider>
}
