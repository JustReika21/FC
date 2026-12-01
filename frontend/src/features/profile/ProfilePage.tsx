import { useParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { addSoftHyphens } from '../../shared/text/addSoftHyphens'
import { useResource } from '../courses/useResource'

type ProfileRead = { username: string; bio: string | null }

export function ProfilePage() {
  const { userId = '' } = useParams()
  const path = /^\d+$/.test(userId) ? `/profiles/${userId}` : null
  const { result, retry } = useResource<ProfileRead>(path)
  const bio = result.status === 'success' ? result.data.bio?.trim() : undefined

  return <main className="container profile-page">
    {path === null ? <h1 className="profile-name">Профиль не найден</h1> : <>
      {result.status === 'loading' && <p className="loading" role="status">Загружаем профиль…</p>}
      {result.status === 'error' && <div className="notice">
        {result.error instanceof ApiError && result.error.status === 404
          ? <h1 className="profile-name">Профиль не найден</h1>
          : <p role="alert">Не удалось загрузить профиль.</p>}
        <button onClick={retry}>Повторить</button>
      </div>}
      {result.status === 'success' && <div className="glass-card profile-card">
        <div className="profile-header">
          <span className="profile-avatar" aria-hidden="true">{Array.from(result.data.username.trim())[0]?.toLocaleUpperCase('ru') ?? '?'}</span>
          <h1 className="profile-name">{result.data.username}</h1>
        </div>
        <dl className="profile-bio">
          <dt>О себе:</dt>{' '}
          <dd className={bio ? undefined : 'profile-bio-placeholder'}>{bio ? addSoftHyphens(bio) : 'здесь могла бы быть ваша реклама'}</dd>
        </dl>
      </div>}
    </>}
  </main>
}
