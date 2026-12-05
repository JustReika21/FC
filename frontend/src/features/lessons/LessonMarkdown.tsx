import { Children } from 'react'
import Markdown, { type Components } from 'react-markdown'
import { addSoftHyphens } from '../../shared/text/addSoftHyphens'
import type { LessonPreview } from './CourseLessons'

export type LessonContent = {
  id: number
  position: number
  type: 'text' | 'python' | 'java'
  content: string
  default_code: string | null
}

export type Lesson = LessonPreview & { contents: LessonContent[] }

export function LessonMarkdown({ text }: { text: string }) {
  const components: Components = {
    p: ({ children }) => <p>
      {Children.map(children, child => typeof child === 'string' ? addSoftHyphens(child) : child)}
    </p>,
    strong: ({ node, children }) => {
      const start = node?.position?.start.offset
      const Tag = start !== undefined && text.startsWith('__', start) ? 'em' : 'strong'
      return <Tag>{children}</Tag>
    },
  }
  return <Markdown components={components} skipHtml disallowedElements={['img']}>{text}</Markdown>
}
