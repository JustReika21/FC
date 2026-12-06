import type { Ref } from 'react'

export function EditTextTrigger({ heading = false, overlay = false, value, displayValue, disabled, onEdit, buttonRef }: {
  heading?: boolean
  overlay?: boolean
  value: string
  displayValue?: string
  disabled?: boolean
  onEdit: () => void
  buttonRef?: Ref<HTMLButtonElement>
}) {
  const Text = heading ? 'h1' : 'p'
  const trigger = <button className="course-edit-text" type="button" disabled={disabled} onClick={onEdit}
    ref={buttonRef} aria-label={overlay || (displayValue !== undefined && displayValue !== value) ? value : undefined}>
    {!overlay && (displayValue ?? value)}<span className="course-edit-hint" aria-hidden="true">Изменить</span>
  </button>
  return overlay ? trigger : <Text>{trigger}</Text>
}
