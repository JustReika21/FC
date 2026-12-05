export function EditTextTrigger({ heading = false, value, disabled, onEdit }: {
  heading?: boolean
  value: string
  disabled?: boolean
  onEdit: () => void
}) {
  const Text = heading ? 'h1' : 'p'
  return <Text>
    <button className="course-edit-text" type="button" disabled={disabled} onClick={onEdit}>
      {value}<span className="course-edit-hint" aria-hidden="true">Изменить</span>
    </button>
  </Text>
}
