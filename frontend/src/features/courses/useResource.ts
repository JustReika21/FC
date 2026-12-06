import { useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { request } from '../../shared/api/client'
import { ResourceCache } from './ResourceCacheProvider'

type Result<T> = { status: 'loading' } | { status: 'success'; data: T } | { status: 'error'; error: unknown }
type ResourceLoader<T> = (path: string, options: { signal: AbortSignal }) => Promise<T>

export function useInvalidateResource() {
  const cache = useContext(ResourceCache)
  return useCallback((path: string, scope: object = request) => cache?.invalidate(scope, path), [cache])
}

export function useStorePublicResource() {
  const cache = useContext(ResourceCache)
  return (path: string, data: unknown) => {
    cache?.invalidate(request, path)
    cache?.write(request, path, data)
  }
}

export function useResource<T>(path: string | null, load: ResourceLoader<T> = request<T>, scope: object = load) {
  const cache = useContext(ResourceCache)
  const [attempt, setAttempt] = useState(0)
  const query = useMemo(() => {
    const cached = path !== null ? cache?.read(scope, path) : undefined
    return { path, load, scope, attempt, cached }
  }, [path, load, scope, attempt, cache])
  const [response, setResponse] = useState<{ query: typeof query; result: Result<T> }>()

  useEffect(() => {
    if (query.path === null) return
    const { path, load, scope } = query
    const controller = new AbortController()
    const revision = cache?.revision(scope)
    load(path, { signal: controller.signal }).then(
      data => {
        if (controller.signal.aborted) return
        if (cache && cache.revision(scope) === revision) cache.write(scope, path, data)
        setResponse({ query, result: { status: 'success', data } })
      },
      error => {
        if (controller.signal.aborted) return
        if (cache && cache.revision(scope) === revision) cache.forget(scope, path)
        setResponse({ query, result: { status: 'error', error } })
      },
    )
    return () => controller.abort()
  }, [query, cache])

  const settled = response?.query === query
  const previous = response?.query.path === path && response.query.load === load
    && response.query.scope === scope && response.result.status === 'success'
    ? response.result : undefined
  const cached: Result<T> | undefined = previous
    ?? (query.cached && { status: 'success', data: query.cached.data as T })
  const result: Result<T> = settled ? response.result
    : cached ?? { status: 'loading' }
  return { result, refreshing: !settled && Boolean(cached), retry: () => setAttempt(n => n + 1) }
}
