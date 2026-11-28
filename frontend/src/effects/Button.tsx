// The Sakuga button, or a native one when animations are off. Its press effects
// play on every click; done() is called only after a confirmed success.
import './elements'
import { useSakuga } from './loader'

/** What a ref to a button offers. A native button has no done(). */
export type ButtonElement = HTMLElement & { done?: () => void }

export default function Button({
  variant = 'secondary',
  type = 'button',
  disabled,
  onClick,
  className = '',
  children,
  ref,
}: {
  variant?: 'primary' | 'secondary'
  type?: 'button' | 'submit'
  disabled?: boolean
  onClick?: () => void
  className?: string
  children: React.ReactNode
  ref?: React.Ref<ButtonElement>
}) {
  if (useSakuga('button')) {
    return (
      <sakuga-button
        ref={ref}
        class={`sk-block ${className}`}
        variant={variant}
        type={type}
        disabled={disabled}
        onClick={onClick}
      >
        {children}
      </sakuga-button>
    )
  }
  return (
    <button
      ref={ref as React.Ref<HTMLButtonElement>}
      type={type}
      className={`button w-full ${variant === 'primary' ? 'button-primary' : ''} ${className}`}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  )
}

/**
 * A Sakuga submit button is not a native one, so Enter in a field would not send
 * the form. This hidden button, first in the form, restores that.
 */
export function ImplicitSubmit({ disabled }: { disabled?: boolean }) {
  if (!useSakuga('button')) return null
  return (
    <button
      type="submit"
      className="sr-only"
      tabIndex={-1}
      aria-hidden="true"
      disabled={disabled}
    />
  )
}
