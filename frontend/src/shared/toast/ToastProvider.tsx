import { createContext, useCallback, useContext, useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { ToastContext } from './useToast'

const duration = 2000
const closeDuration = 240
type Toast = { id: number; message: string }
const ToastViewportContext = createContext<{ toasts: Toast[]; dismiss: (id: number) => void } | null>(null)

function ToastItem({ id, message, dismiss }: Toast & { dismiss: (id: number) => void }) {
  const [closing, setClosing] = useState(false)
  const close = useCallback(() => {
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      dismiss(id)
    } else {
      setClosing(true)
    }
  }, [dismiss, id])

  useEffect(() => {
    const timer = closing
      ? window.setTimeout(() => dismiss(id), closeDuration)
      : window.setTimeout(close, duration)
    return () => window.clearTimeout(timer)
  }, [close, closing, dismiss, id])

  return <div className="toast" data-closing={closing ? '' : undefined} inert={closing}>
    <span className="toast-icon" aria-hidden="true">✓</span>
    <p>{message}</p>
    <button className="toast-close" type="button" aria-label="Закрыть уведомление" onClick={close}>
      <span aria-hidden="true">×</span>
    </button>
    <div className="toast-track" aria-hidden="true"><div className="toast-timer" /></div>
  </div>
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const nextId = useRef(0)
  const showToast = useCallback((message: string) => {
    const id = nextId.current++
    setToasts(current => [...current, { id, message }])
  }, [])
  const dismiss = useCallback((id: number) => {
    setToasts(current => current.filter(toast => toast.id !== id))
  }, [])

  return <ToastContext.Provider value={showToast}>
    <ToastViewportContext.Provider value={{ toasts, dismiss }}>
      {children}
    </ToastViewportContext.Provider>
  </ToastContext.Provider>
}

export function ToastViewport() {
  const viewport = useContext(ToastViewportContext)
  if (!viewport) throw new Error('Для уведомлений нужен ToastProvider.')
  const { toasts, dismiss } = viewport

  return <div className="toast-stack" role="log" aria-label="Уведомления" aria-relevant="additions"
    style={{ '--toast-duration': `${duration}ms`, '--toast-close-duration': `${closeDuration}ms` } as CSSProperties}>
    {toasts.map(toast => <ToastItem key={toast.id} {...toast} dismiss={dismiss} />)}
  </div>
}
