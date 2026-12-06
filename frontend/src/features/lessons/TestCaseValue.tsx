import { useLayoutEffect, useRef, useState } from 'react'

export function TestCaseValue({ value }: { value: string }) {
  const container = useRef<HTMLPreElement>(null)
  const [overflows, setOverflows] = useState(false)
  const [expanded, setExpanded] = useState(false)

  useLayoutEffect(() => {
    const element = container.current
    if (!element || expanded) return

    function measure() {
      const text = element?.querySelector('.test-case-value-text')
      if (text) setOverflows(text.scrollHeight > text.clientHeight || text.scrollWidth > text.clientWidth)
    }

    measure()
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [value, expanded])

  const text = <span className="test-case-value-text">{value}</span>
  return <pre className="test-case-value" ref={container} data-expanded={expanded}>
    {overflows || expanded ? <button className="test-case-value-toggle" type="button"
      aria-expanded={expanded} onClick={() => setExpanded(current => !current)}>{text}</button> : text}
  </pre>
}
