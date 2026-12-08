import type { ButtonHTMLAttributes, ReactNode } from 'react';

export const ButtonVariant = {
  PRIMARY: 'primary',
  SECONDARY: 'secondary',
  DANGER: 'danger',
  GHOST: 'ghost',
} as const;
export type ButtonVariant = (typeof ButtonVariant)[keyof typeof ButtonVariant];

export const ButtonSize = {
  SM: 'sm',
  MD: 'md',
} as const;
export type ButtonSize = (typeof ButtonSize)[keyof typeof ButtonSize];

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  fullWidth?: boolean;
  children: ReactNode;
}

const VARIANT_STYLES: Record<ButtonVariant, string> = {
  primary: 'bg-[var(--app-accent)] text-[var(--app-accent-text)] hover:opacity-90',
  secondary: 'bg-[var(--app-surface)] text-[var(--app-text)] border border-[var(--app-border)] hover:opacity-90',
  danger: 'bg-[var(--app-danger)] text-white hover:opacity-90',
  ghost: 'bg-transparent text-[var(--app-text)] hover:bg-black/5',
};

const SIZE_STYLES: Record<ButtonSize, string> = {
  sm: 'px-3 py-1.5 text-sm rounded-lg',
  md: 'px-4 py-2.5 text-sm font-medium rounded-xl',
};

export function Button({
  variant = ButtonVariant.PRIMARY,
  size = ButtonSize.MD,
  fullWidth = false,
  className = '',
  disabled,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type="button"
      disabled={disabled}
      className={`inline-flex items-center justify-center gap-2 transition cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed ${VARIANT_STYLES[variant]} ${SIZE_STYLES[size]} ${fullWidth ? 'w-full' : ''} ${className}`.trim()}
      {...rest}
    >
      {children}
    </button>
  );
}
