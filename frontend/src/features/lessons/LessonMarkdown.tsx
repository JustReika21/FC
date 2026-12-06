import { Children } from 'react'
import Markdown, { type Components } from 'react-markdown'
import { addSoftHyphens } from '../../shared/text/addSoftHyphens'
import type { LessonPreview } from './CourseLessons'
import { LessonMarkdownCode, type LessonMarkdownEdit } from './LessonMarkdownCode'

export type LessonContent = {
  id: number
  position: number
  type: 'text' | 'python' | 'java'
  content: string
  default_code: string | null
}

export type Lesson = LessonPreview & { completed: boolean; contents: LessonContent[] }

export function LessonMarkdown({ text, editing }: { text: string; editing?: LessonMarkdownEdit }) {
  const components: Components = {
    p: ({ children }) => <p>
      {Children.map(children, child => typeof child === 'string' ? addSoftHyphens(child) : child)}
    </p>,
    strong: ({ node, children }) => {
      const start = node?.position?.start.offset
      const Tag = start !== undefined && text.startsWith('__', start) ? 'em' : 'strong'
      return <Tag>{children}</Tag>
    },
    pre: ({ node, children }) => {
      const code = node?.children[0]
      if (code?.type !== 'element' || code.tagName !== 'code') return <pre>{children}</pre>
      const content = code.children[0]
      const value = content?.type === 'text' ? content.value.replace(/\n$/, '') : ''
      const language = Array.isArray(code.properties.className)
        ? code.properties.className.find(name => typeof name === 'string' && name.startsWith('language-'))
        : undefined
      return <LessonMarkdownCode code={value} editing={editing}
        language={typeof language === 'string' ? language.slice(9) : undefined} />
    },
    code: ({ children }) => typeof children === 'string'
      ? <LessonMarkdownCode code={children} editing={editing} inline />
      : <code>{children}</code>,
  }
  return <Markdown components={components} skipHtml disallowedElements={['img']}>{text}</Markdown>
}
