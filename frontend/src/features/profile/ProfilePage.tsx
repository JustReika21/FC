import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import { useResource } from '../courses/useResource'
import { ProfileCourses } from './ProfileCourses'
import { ProfileEditor } from './ProfileEditor'
import { ProfileInfo, type ProfileRead } from './ProfileInfo'

function ProfileCard({ profile, editRequest }: { profile: ProfileRead; editRequest?: SessionRequest }) {
  const [current, setCurrent] = useState(profile)

  return <div className="glass-card profile-card">
    {editRequest ? <ProfileEditor profile={current} request={editRequest} onSave={setCurrent} />
      : <ProfileInfo profile={current} />}
  </div>
}

export function ProfilePage() {
  const { userId = '' } = useParams()
  const { session } = useAuth()
  const path = /^\d+$/.test(userId) ? `/profiles/${userId}` : null
  const { result, retry } = useResource<ProfileRead>(path)
  const editRequest = session.status === 'authenticated' && session.userId === Number(userId) ? session.request : undefined

  return <main className="container profile-page">
    {path === null ? <h1 className="profile-name">Профиль не найден</h1> : <>
      {result.status === 'loading' && <p className="loading" role="status">Загружаем профиль…</p>}
      {result.status === 'error' && <div className="notice">
        {result.error instanceof ApiError && result.error.status === 404
          ? <h1 className="profile-name">Профиль не найден</h1>
          : <p role="alert">Не удалось загрузить профиль.</p>}
        <button onClick={retry}>Повторить</button>
      </div>}
      {result.status === 'success' && <>
        <ProfileCard key={userId} profile={result.data} editRequest={editRequest} />
        <ProfileCourses userId={userId} ownProfile={Boolean(editRequest)} />
      </>}
    </>}
  </main>
}
