const graphemes = typeof Intl.Segmenter === 'function' ? new Intl.Segmenter() : undefined

export function addSoftHyphens(paragraph: string) {
  if (!graphemes) return paragraph
  // У слитных строк и длинных идентификаторов может не быть словарных переносов.
  return paragraph.replace(/[\p{L}\p{M}\p{N}_]{24,}/gu, word =>
    Array.from(graphemes.segment(word), ({ segment }) => segment).join('\u00ad'),
  )
}
