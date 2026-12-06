import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { ApiError } from '../../shared/api/client'
import { useAuth, type SessionRequest } from '../auth/AuthProvider'
import { useResource, useStorePublicResource } from '../courses/useResource'
import { ProfileCourses } from './ProfileCourses'
import { ProfileEditor } from './ProfileEditor'
import { ProfileInfo, type ProfileRead } from './ProfileInfo'
import { LoadingRing } from '../../shared/ui/LoadingRing'

function ProfileCard({ profile, path, editRequest }: { profile: ProfileRead; path: string; editRequest?: SessionRequest }) {
  const store = useStorePublicResource()
  const [current, setCurrent] = useState<ProfileRead>()

  return <div className="glass-card profile-card">
    {editRequest ? <ProfileEditor profile={current ?? profile} request={editRequest} onSave={updated => {
      store(path, updated)
      setCurrent(updated)
    }} />
      : <ProfileInfo profile={profile} />}
  </div>
}

export function ProfilePage() {
  const { userId = '' } = useParams()
  const { session } = useAuth()
  const path = /^\d+$/.test(userId) ? `/profiles/${userId}` : null
  const { result, refreshing, retry } = useResource<ProfileRead>(path)
  const ownProfile = session.status === 'authenticated' && session.userId === Number(userId)
  const editRequest = ownProfile && !refreshing ? session.request : undefined

  return <main className="container profile-page">
    {path === null ? <h1 className="profile-name">Профиль не найден</h1> : <>
      {result.status === 'loading' && <LoadingRing label="Загружаем профиль" size="page" />}
      {result.status === 'error' && <div className="notice">
        {result.error instanceof ApiError && result.error.status === 404
          ? <h1 className="profile-name">Профиль не найден</h1>
          : <p role="alert">Не удалось загрузить профиль.</p>}
        <button onClick={retry}>Повторить</button>
      </div>}
      {result.status === 'success' && <>
        <ProfileCard key={userId} profile={result.data} path={path} editRequest={editRequest} />
        <ProfileCourses userId={userId} ownProfile={ownProfile} />
      </>}
    </>}
  </main>
}
