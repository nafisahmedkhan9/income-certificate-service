import { LoaderCircle } from 'lucide-react'
import type { ButtonHTMLAttributes } from 'react'

const BASE =
  'inline-flex min-h-11 items-center justify-center gap-2 rounded-md px-4 py-2 text-center font-medium transition-colors disabled:opacity-60'
const VARIANTS = {
  primary: 'bg-brand-800 text-white hover:bg-brand-900',
  secondary: 'border border-line bg-white text-ink hover:bg-brand-50',
  danger: 'bg-red-800 text-white hover:bg-red-900',
  plain: 'text-brand-700 hover:bg-brand-50',
}
export type ButtonVariant = keyof typeof VARIANTS

/** For links that look like buttons. */
export const buttonClass = (variant: ButtonVariant = 'primary') => `${BASE} ${VARIANTS[variant]}`

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant
  busy?: boolean
}

export function Button({ variant, busy, disabled, className = '', children, ...rest }: Props) {
  return (
    <button
      type="button"
      {...rest}
      disabled={disabled || busy}
      className={`${buttonClass(variant)} ${className}`}
    >
      {busy && <LoaderCircle aria-hidden className="size-5 animate-spin" />}
      {children}
    </button>
  )
}
