import { parser } from '@lezer/python'
import { useLayoutEffect, useMemo, useRef, type KeyboardEvent } from 'react'
import { codeLineNumbers, highlightPython } from './lessonCode'

type LessonCodeEditorProps = {
  id: string
  language: 'Python' | 'Java'
  active: boolean
  value: string
  onChange: (value: string) => void
  disabled?: boolean
  hidden?: boolean
}

const pythonIndent = '    '
function lineStartAt(code: string, position: number) {
  return position === 0 ? 0 : code.lastIndexOf('\n', position - 1) + 1
}

function nextPythonIndent(codeBeforeCursor: string) {
  const line = codeBeforeCursor.slice(lineStartAt(codeBeforeCursor, codeBeforeCursor.length))
  const currentIndent = line.match(/^[ \t]*/)?.[0] ?? ''
  if (!line.includes(':')) return currentIndent

  const tree = parser.parse(codeBeforeCursor)
  let lastToken = tree.resolveInner(codeBeforeCursor.trimEnd().length, -1)
  if (lastToken.name === 'Comment') {
    lastToken = tree.resolveInner(codeBeforeCursor.slice(0, lastToken.from).trimEnd().length, -1)
  }

  const body = lastToken.parent
  if (lastToken.name === ':' && (body?.name === 'Body' || body?.name === 'MatchBody') && body.parent) {
    const header = codeBeforeCursor.slice(lineStartAt(codeBeforeCursor, body.parent.from))
    return (header.match(/^[ \t]*/)?.[0] ?? '') + pythonIndent
  }
  return currentIndent
}

export function LessonCodeEditor({ id, language, active, value, onChange, disabled, hidden }: LessonCodeEditorProps) {
  const editor = useRef<HTMLTextAreaElement>(null)
  const highlight = useRef<HTMLPreElement>(null)
  const gutter = useRef<HTMLSpanElement>(null)
  const moveFocusOnTab = useRef(false)
  const isPython = active && language === 'Python'
  const pythonCode = useMemo(() => {
    if (!isPython) return null
    const code = value.replace(/\r\n?/g, '\n')
    return { markup: highlightPython(code), lineNumbers: codeLineNumbers(code) }
  }, [isPython, value])
  const hintId = `${id}-keyboard-hint`

  function syncScroll() {
    const field = editor.current
    const preview = highlight.current
    const numbers = gutter.current
    if (!field || !preview || !numbers) return
    preview.style.width = `${field.clientWidth}px`
    preview.style.height = `${field.clientHeight}px`
    preview.scrollTop = field.scrollTop
    preview.scrollLeft = field.scrollLeft
    numbers.style.height = `${field.clientHeight}px`
    numbers.scrollTop = field.scrollTop
  }

  useLayoutEffect(syncScroll, [hidden, isPython, value])
  useLayoutEffect(() => {
    if (!isPython || !editor.current) return
    const observer = new ResizeObserver(syncScroll)
    observer.observe(editor.current)
    return () => observer.disconnect()
  }, [isPython])

  function insertText(field: HTMLTextAreaElement, text: string) {
    // insertText preserves the browser's undo history for textarea edits.
    if (!document.execCommand?.('insertText', false, text)) {
      field.setRangeText(text, field.selectionStart, field.selectionEnd, 'end')
      onChange(field.value)
    }
  }

  function deleteText(field: HTMLTextAreaElement, from: number, to: number) {
    field.setSelectionRange(from, to)
    if (!document.execCommand?.('delete')) {
      field.setRangeText('', from, to, 'start')
      onChange(field.value)
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (!isPython || event.altKey || event.metaKey || event.nativeEvent.isComposing) return
    if (event.ctrlKey && !event.shiftKey && event.code === 'KeyM') {
      event.preventDefault()
      moveFocusOnTab.current = true
      return
    }
    if (event.ctrlKey) return
    const field = event.currentTarget
    if (event.key === 'Enter' && !event.shiftKey) {
      const indent = nextPythonIndent(field.value.slice(0, field.selectionStart))
      if (indent) {
        event.preventDefault()
        insertText(field, `\n${indent}`)
      }
      return
    }
    if (event.key === 'Backspace' && !event.shiftKey) {
      const { selectionStart, selectionEnd, value } = field
      if (selectionStart !== selectionEnd) return
      const lineStart = lineStartAt(value, selectionStart)
      const indent = value.slice(lineStart, selectionStart)
      if (!/^ +$/.test(indent)) return

      const amount = indent.length % pythonIndent.length || pythonIndent.length
      event.preventDefault()
      deleteText(field, selectionStart - amount, selectionStart)
      return
    }
    if (event.key !== 'Tab') return
    if (moveFocusOnTab.current) {
      moveFocusOnTab.current = false
      return
    }

    event.preventDefault()
    if (event.shiftKey) {
      const { selectionStart, selectionEnd, selectionDirection } = field
      const lineStart = lineStartAt(field.value, selectionStart)
      const indentLength = field.value.slice(lineStart, lineStart + pythonIndent.length).match(/^ +/)?.[0].length ?? 0
      if (indentLength === 0) return

      deleteText(field, lineStart, lineStart + indentLength)
      field.setSelectionRange(Math.max(lineStart, selectionStart - indentLength),
        Math.max(lineStart, selectionEnd - indentLength), selectionDirection)
      return
    }

    insertText(field, pythonIndent)
  }

  return <div className={`lesson-code-editor${isPython ? ' lesson-code-editor-python' : ''}`} hidden={hidden}>
    {pythonCode && <>
      <span className="visually-hidden" id={hintId}>
        Enter автоматически ставит отступ. Tab вставляет четыре пробела. Shift+Tab уменьшает отступ.
        Чтобы выйти из редактора, нажмите Ctrl+M, затем Tab.
      </span>
      <span className="lesson-workspace-editor lesson-code-line-numbers" ref={gutter} aria-hidden="true">
        {pythonCode.lineNumbers}
      </span>
      <pre className="lesson-workspace-editor lesson-code-highlight" ref={highlight} aria-hidden="true">
        <code className="lesson-syntax">{pythonCode.markup}</code>{'\u200b'}
      </pre>
    </>}
    <textarea className="lesson-workspace-editor" id={id} ref={editor} value={value}
      aria-label={`Код — ${language}`} aria-describedby={isPython ? hintId : undefined}
      disabled={disabled} spellCheck={false} autoCapitalize="off" autoCorrect="off" wrap="off"
      onBlur={() => { moveFocusOnTab.current = false }}
      onChange={event => onChange(event.currentTarget.value)} onScroll={syncScroll} onKeyDown={handleKeyDown} />
  </div>
}
