import type { ButtonHTMLAttributes, ReactNode } from 'react';

export const IconButtonTone = {
  DEFAULT: 'default',
  DANGER: 'danger',
} as const;
export type IconButtonTone = (typeof IconButtonTone)[keyof typeof IconButtonTone];

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  label: string;
  tone?: IconButtonTone;
  children: ReactNode;
}

const TONE_STYLES: Record<IconButtonTone, string> = {
  default: 'text-[var(--app-text)] hover:bg-black/5',
  danger: 'text-[var(--app-danger)] hover:bg-red-500/10',
};

export function IconButton({
  label,
  tone = IconButtonTone.DEFAULT,
  className = '',
  children,
  ...rest
}: IconButtonProps) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={`inline-flex items-center justify-center p-2 rounded-lg transition cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed ${TONE_STYLES[tone]} ${className}`.trim()}
      {...rest}
    >
      {children}
    </button>
  );
}
