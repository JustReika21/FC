import { highlightTree, tagHighlighter, tags } from '@lezer/highlight'
import { parser } from '@lezer/python'
import type { ReactNode } from 'react'

const pythonHighlight = tagHighlighter([
  { tag: tags.keyword, class: 'python-keyword' },
  { tag: [tags.function(tags.variableName), tags.function(tags.propertyName), tags.className], class: 'python-function' },
  { tag: [tags.variableName, tags.propertyName], class: 'python-variable' },
  { tag: tags.string, class: 'python-string' },
  { tag: [tags.number, tags.atom], class: 'python-literal' },
  { tag: [tags.comment, tags.meta], class: 'python-comment' },
])

function forEachPythonPart(code: string, append: (text: string, classes?: string) => void) {
  let end = 0
  highlightTree(parser.parse(code), pythonHighlight, (from, to, classes) => {
    append(code.slice(end, from))
    append(code.slice(from, to), classes)
    end = to
  })
  append(code.slice(end))
}

export function highlightPython(code: string) {
  const parts: ReactNode[] = []
  forEachPythonPart(code, (text, classes) => {
    parts.push(classes ? <span key={parts.length} className={classes}>{text}</span> : text)
  })
  return parts
}

export function codeLineNumbers(code: string) {
  return code.split('\n').map((_, index) => index + 1).join('\n')
}

export function LessonConsoleLines({ code, python }: { code: string; python?: boolean }) {
  const lines: ReactNode[][] = [[]]
  function append(text: string, classes?: string) {
    text.split('\n').forEach((part, index) => {
      if (index > 0) lines.push([])
      const line = lines[lines.length - 1]
      if (part) line.push(classes ? <span key={line.length} className={classes}>{part}</span> : part)
    })
  }
  if (python) forEachPythonPart(code, append)
  else append(code)

  return lines.map((line, index) => <span className="lesson-console-line" key={index}
    data-line-number={code ? index + 1 : undefined}>
    {line}{index < lines.length - 1 ? '\n' : null}
  </span>)
}
