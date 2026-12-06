import { useEffect, useId, useRef, useState } from 'react'
import { EditTextTrigger } from './EditTextTrigger'
import { hyphenateCourseText } from './hyphenateCourseText'

const previewLines = 3

export function CourseDescription({ value, onEdit, disabled }: {
  value: string
  onEdit?: () => void
  disabled?: boolean
}) {
  const contentId = useId()
  const contentRef = useRef<HTMLParagraphElement>(null)
  const [expanded, setExpanded] = useState(false)
  const [overflows, setOverflows] = useState(false)

  useEffect(() => {
    const content = contentRef.current
    if (!content) return

    const update = () => {
      const lineHeight = parseFloat(getComputedStyle(content).lineHeight)
      setOverflows(content.scrollHeight > Math.ceil(lineHeight * previewLines))
    }

    update()
    const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(update)
    observer?.observe(content)
    document.fonts?.addEventListener('loadingdone', update)
    return () => {
      observer?.disconnect()
      document.fonts?.removeEventListener('loadingdone', update)
    }
  }, [value, expanded])

  return <div className="course-description">
    <div className="course-description-preview">
      <p id={contentId} ref={contentRef} className="course-description-content"
        data-expanded={expanded} style={{ WebkitLineClamp: expanded ? undefined : previewLines }}>
        {hyphenateCourseText(value)}
      </p>
      {onEdit && <EditTextTrigger overlay value={value} disabled={disabled} onEdit={onEdit} />}
    </div>
    {overflows && <button className="course-description-toggle" type="button" aria-controls={contentId}
      aria-expanded={expanded} onClick={() => setExpanded(current => !current)}>
      {expanded ? 'Свернуть' : 'Показать полностью'}
    </button>}
  </div>
}
