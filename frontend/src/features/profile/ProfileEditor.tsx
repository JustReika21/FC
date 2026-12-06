import { useEffect, useRef, useState, type FormEvent } from 'react'
import { errorMessage } from '../../shared/api/client'
import { addSoftHyphens } from '../../shared/text/addSoftHyphens'
import { useToast } from '../../shared/toast/useToast'
import type { SessionRequest } from '../auth/AuthProvider'
import { emptyBioText, ProfileInfo, type ProfileRead } from './ProfileInfo'
import { LoadingButtonLabel } from '../../shared/ui/LoadingRing'

function editableText(event: FormEvent<HTMLSpanElement>) {
  const { innerText, textContent } = event.currentTarget
  return (innerText ?? textContent ?? '').replaceAll('\u00ad', '')
}

export function ProfileEditor({ profile, request, onSave }: {
  profile: ProfileRead
  request: SessionRequest
  onSave: (profile: ProfileRead) => void
}) {
  const showToast = useToast()
  const [draft, setDraft] = useState({ username: profile.username, bio: profile.bio?.trim() ?? '' })
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const inFlight = useRef<AbortController | null>(null)
  const usernameRef = useRef<HTMLSpanElement>(null)
  const bioRef = useRef<HTMLSpanElement>(null)

  useEffect(() => () => inFlight.current?.abort(), [])

  const username = draft.username.replace(/\s*\n\s*/g, ' ').trim()
  const bio = draft.bio.trim() || null
  const changes: Partial<ProfileRead> = {}
  if (username !== profile.username.trim()) changes.username = username
  if (bio !== (profile.bio?.trim() || null)) changes.bio = bio

  const usernameLength = Array.from(username).length
  const bioLength = Array.from(bio ?? '').length
  const invalidUsername = changes.username !== undefined && (usernameLength < 2 || usernameLength > 64)
  const invalidBio = changes.bio !== undefined && bioLength > 128
  const changed = Object.keys(changes).length > 0
  const hasDraft = draft.username !== profile.username || draft.bio !== (profile.bio?.trim() ?? '')
  const canSave = changed && !invalidUsername && !invalidBio

  function reset(value: ProfileRead) {
    const bio = value.bio?.trim() ?? ''
    if (usernameRef.current) usernameRef.current.textContent = value.username
    if (bioRef.current) bioRef.current.textContent = addSoftHyphens(bio)
    setDraft({ username: value.username, bio })
    setError('')
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canSave || inFlight.current) return

    const controller = new AbortController()
    inFlight.current = controller
    setPending(true)
    setError('')
    try {
      const updated = await request<ProfileRead>('/profiles', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(changes),
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      reset(updated)
      onSave(updated)
      showToast('Профиль сохранён.')
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    } finally {
      inFlight.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return <form onSubmit={save}>
    <ProfileInfo profile={profile} editor={{
      username: <span className="profile-editable" ref={usernameRef} role="textbox" aria-label="Имя пользователя"
        aria-invalid={invalidUsername} aria-disabled={pending} contentEditable={pending ? false : 'plaintext-only'}
        suppressContentEditableWarning
        onInput={event => {
          const value = editableText(event)
          setDraft(previous => ({ ...previous, username: value }))
        }} onKeyDown={event => {
          if (event.key === 'Enter' && !event.nativeEvent.isComposing) event.preventDefault()
        }}>{profile.username}</span>,
      bio: <span className="profile-editable profile-editable-bio" ref={bioRef} role="textbox" aria-label="О себе"
        aria-multiline="true" aria-placeholder={emptyBioText} aria-invalid={invalidBio} aria-disabled={pending}
        contentEditable={pending ? false : 'plaintext-only'} suppressContentEditableWarning data-empty={!draft.bio}
        onInput={event => {
          const value = editableText(event)
          setDraft(previous => ({ ...previous, bio: value }))
        }}>{addSoftHyphens(profile.bio?.trim() ?? '')}</span>,
    }} />
    {invalidUsername && <p role="alert">Имя должно содержать от 2 до 64 символов.</p>}
    {invalidBio && <p role="alert">Описание должно содержать не более 128 символов.</p>}
    {error && <p className="form-message" role="alert">{error}</p>}
    {hasDraft && <div className="profile-editor-actions">
      <button type="submit" disabled={!canSave || pending} aria-busy={pending}>
        <LoadingButtonLabel pending={pending}>Сохранить</LoadingButtonLabel>
      </button>
      <button type="button" disabled={pending} onClick={() => reset(profile)}>Отмена</button>
    </div>}
  </form>
}
