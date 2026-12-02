import { useEffect, useState, type ReactNode } from 'react'

export function CourseFieldHelp({ id, label, children }: { id: string; label: string; children: ReactNode }) {
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    if (!visible) return
    function dismiss(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        event.preventDefault()
        setVisible(false)
      }
    }
    document.addEventListener('keydown', dismiss)
    return () => document.removeEventListener('keydown', dismiss)
  }, [visible])

  return <span onPointerEnter={event => { if (event.pointerType === 'mouse') setVisible(true) }}
    onPointerLeave={event => { if (event.pointerType === 'mouse') setVisible(false) }}>
    <button className="glass-button course-field-info" type="button" aria-label={`Подсказка к полю «${label}»`}
      aria-describedby={id} aria-controls={id} aria-expanded={visible}
      onFocus={event => { if (event.currentTarget.matches(':focus-visible')) setVisible(true) }}
      onBlur={() => setVisible(false)}
      onClick={event => {
        const click = event.nativeEvent
        if (click instanceof PointerEvent && click.pointerType === 'mouse') setVisible(true)
        else setVisible(current => !current)
      }}>i</button>
    <span className="course-field-hint" id={id} role="tooltip" aria-hidden={!visible}>{children}</span>
  </span>
}
