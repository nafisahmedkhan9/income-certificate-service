import { CircleAlert, CircleCheck, X } from 'lucide-react'
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

interface Toast {
  id: number
  text: string
  kind: 'success' | 'error'
}

const ToastContext = createContext<(text: string, kind?: Toast['kind']) => void>(() => {})

export function ToastProvider({ children }: { children: ReactNode }) {
  const { t } = useTranslation()
  const [toast, setToast] = useState<Toast | null>(null)
  const show = useCallback(
    (text: string, kind: Toast['kind'] = 'success') => setToast({ id: Date.now(), text, kind }),
    [],
  )

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), toast.kind === 'error' ? 12000 : 6000)
    return () => clearTimeout(timer)
  }, [toast])

  return (
    <ToastContext value={show}>
      {children}
      <div
        role="status"
        className="pointer-events-none fixed inset-x-4 top-4 z-50 flex justify-center"
      >
        {toast && (
          <div
            className={`pointer-events-auto flex max-w-lg items-start gap-3 rounded-lg px-4 py-3 text-white shadow-lg ${
              toast.kind === 'error' ? 'bg-red-800' : 'bg-brand-800'
            }`}
          >
            {toast.kind === 'error' ? (
              <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
            ) : (
              <CircleCheck aria-hidden className="mt-0.5 size-5 shrink-0" />
            )}
            <span>{toast.text}</span>
            <button type="button" onClick={() => setToast(null)} aria-label={t('common.close')}>
              <X aria-hidden className="size-5" />
            </button>
          </div>
        )}
      </div>
    </ToastContext>
  )
}

export const useToast = () => useContext(ToastContext)
