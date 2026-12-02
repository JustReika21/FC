import type { ReactNode } from 'react'
import { addSoftHyphens } from '../../shared/text/addSoftHyphens'

export type ProfileRead = { username: string; bio: string | null }

export const emptyBioText = 'здесь могла бы быть ваша реклама'

export function ProfileInfo({ profile, editor }: {
  profile: ProfileRead
  editor?: { username: ReactNode; bio: ReactNode }
}) {
  const bio = profile.bio?.trim()

  return <>
    <div className="profile-header">
      <span className="profile-avatar" aria-hidden="true">{Array.from(profile.username.trim())[0]?.toLocaleUpperCase('ru') ?? '?'}</span>
      <h1 className="profile-name" aria-label={editor ? profile.username : undefined}>{editor?.username ?? profile.username}</h1>
    </div>
    <dl className="profile-bio">
      <dt>О себе:</dt>{' '}
      <dd className={!editor && !bio ? 'profile-bio-placeholder' : undefined}>
        {editor?.bio ?? (bio ? addSoftHyphens(bio) : emptyBioText)}
      </dd>
    </dl>
  </>
}
