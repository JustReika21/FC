import { useEffect, useRef, useState } from 'react'
import defaultCover from './assets/default.jpg'
import { CourseFieldHelp } from './CourseFieldHelp'
import { CoverCropDialog } from './CoverCropDialog'
import { coverCropStyle, type CourseCoverCrop } from './courseCover'
import { LoadingRing } from '../../shared/ui/LoadingRing'

const maxCoverSize = 2 * 1024 * 1024
const maxCoverPixels = 16_000_000
const center = { zoom: 1, x: 0.5, y: 0.5 }

export type CourseCoverSelection =
  | null
  | { status: 'loading'; previous: Cover | null }
  | Cover

type Cover = { status: 'ready'; crop: CourseCoverCrop; mimeType: string }

export function CourseCoverField({ selection, disabled, onChange }: {
  selection: CourseCoverSelection
  disabled: boolean
  onChange: (selection: CourseCoverSelection) => void
}) {
  const inputRef = useRef<HTMLInputElement>(null)
  const pickerRef = useRef<HTMLButtonElement>(null)
  const pendingUrl = useRef<string | null>(null)
  const savedUrl = useRef('')
  const [draft, setDraft] = useState<Cover | null>(null)
  const [error, setError] = useState('')
  const cover = selection?.status === 'loading' ? selection.previous : selection

  useEffect(() => () => {
    if (pendingUrl.current) URL.revokeObjectURL(pendingUrl.current)
    URL.revokeObjectURL(savedUrl.current)
    pendingUrl.current = null
    savedUrl.current = ''
  }, [])

  async function openImage(src: string, mimeType: string, objectUrl = '') {
    if (pendingUrl.current) URL.revokeObjectURL(pendingUrl.current)
    pendingUrl.current = objectUrl
    onChange({ status: 'loading', previous: cover })
    const image = new Image()
    image.src = src
    let message = ''
    try {
      await image.decode()
      if (image.naturalWidth * image.naturalHeight > maxCoverPixels) {
        message = 'Обложка не должна превышать 16 миллионов пикселей.'
      }
    } catch {
      message = 'Не удалось открыть обложку. Выберите корректное изображение JPEG или PNG.'
    }
    if (pendingUrl.current !== objectUrl) return
    onChange(cover)
    if (message) {
      URL.revokeObjectURL(objectUrl)
      pendingUrl.current = null
      setError(message)
      return
    }
    setDraft({ status: 'ready', crop: { image, ...center }, mimeType })
  }

  function selectCover(file?: File) {
    if (!file) return
    if (file.size > maxCoverSize) {
      setError('Размер обложки не должен превышать 2 МиБ.')
      return
    }
    if (file.type !== 'image/jpeg' && file.type !== 'image/png') {
      setError('Выберите изображение JPEG или PNG.')
      return
    }
    setError('')
    const url = URL.createObjectURL(file)
    void openImage(url, file.type, url)
  }

  function editCover() {
    setError('')
    if (cover) setDraft(cover)
    else void openImage(defaultCover, 'image/jpeg')
  }

  function finishEditing(crop?: CourseCoverCrop) {
    if (draft && crop) {
      if (draft.crop.image !== cover?.crop.image) {
        URL.revokeObjectURL(savedUrl.current)
        savedUrl.current = pendingUrl.current ?? ''
        pendingUrl.current = null
      }
      onChange({ ...draft, crop })
    }
    if (pendingUrl.current) URL.revokeObjectURL(pendingUrl.current)
    pendingUrl.current = null
    setDraft(null)
  }

  const busy = disabled || selection?.status === 'loading'

  return <section className="course-cover-field glass-card" aria-labelledby="course-cover-title">
    <div className="course-field-label">
      <h2 id="course-cover-title">Обложка курса</h2>
      <CourseFieldHelp id="course-cover-hint" label="Обложка курса">
        Можно оставить стандартную обложку или загрузить JPEG или PNG до 2 МиБ и 16 млн пикселей.
      </CourseFieldHelp>
    </div>
    <button className="course-cover-preview glass-button" type="button" disabled={disabled}
      aria-disabled={selection?.status === 'loading' || undefined} aria-busy={selection?.status === 'loading'} aria-haspopup="dialog"
      aria-label="Кадрировать обложку" onClick={() => { if (!busy) editCover() }}>
      {cover
        ? <span className="course-cover-crop"><img src={cover.crop.image.src} alt="" style={coverCropStyle(cover.crop)} /></span>
        : <img className="course-cover" src={defaultCover} width="720" height="480" alt="" />}
      {selection?.status === 'loading' && <LoadingRing label="Загружаем предпросмотр" />}
    </button>
    <button className="glass-button course-cover-picker" type="button" disabled={disabled} ref={pickerRef}
      aria-disabled={selection?.status === 'loading' || undefined}
      aria-describedby={error ? 'course-cover-hint course-cover-error' : 'course-cover-hint'}
      onClick={() => { if (!busy) inputRef.current?.click() }}>
      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none"
        stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 15V3m-4 4 4-4 4 4M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4" />
      </svg>
      {cover ? 'Заменить обложку' : 'Выбрать обложку'}
    </button>
    <input id="course-cover" type="file" accept="image/jpeg,image/png" hidden disabled={busy} ref={inputRef}
      onChange={event => {
        selectCover(event.currentTarget.files?.[0])
        event.currentTarget.value = ''
      }} />
    <button className="glass-button course-cover-reset" type="button" disabled={!cover || busy} onClick={() => {
      URL.revokeObjectURL(savedUrl.current)
      savedUrl.current = ''
      onChange(null)
      setError('')
      pickerRef.current?.focus()
    }}>Сбросить</button>
    {error && <p className="form-message" id="course-cover-error" role="alert">{error}</p>}
    {draft && <CoverCropDialog initialCrop={draft.crop} onFinish={finishEditing} />}
  </section>
}
