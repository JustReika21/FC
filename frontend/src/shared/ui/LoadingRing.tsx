import type { ReactNode } from 'react'

export function LoadingRing({ label, size = 'section', className }: {
  label: string
  size?: 'page' | 'section' | 'inline'
  className?: string
}) {
  return <span className={className ? `loading-ring ${className}` : 'loading-ring'} data-size={size} role="status" aria-label={label} />
}

export function LoadingButtonLabel({ pending, children }: { pending: boolean; children: ReactNode }) {
  return <span className="loading-button-label" data-pending={pending || undefined}>
    {children}
  </span>
}
