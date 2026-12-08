import type { ReactNode } from 'react';

export const TextVariant = {
  TITLE: 'title',
  SUBTITLE: 'subtitle',
  BODY: 'body',
  MUTED: 'muted',
  CAPTION: 'caption',
} as const;
export type TextVariant = (typeof TextVariant)[keyof typeof TextVariant];

const VARIANT_CLASSES: Record<TextVariant, string> = {
  title: 'text-xl font-semibold text-[var(--app-text)]',
  subtitle: 'text-base font-semibold text-[var(--app-text)]',
  body: 'text-sm text-[var(--app-text)]',
  muted: 'text-sm text-[var(--app-hint)]',
  caption: 'text-xs text-[var(--app-hint)]',
};

interface TextProps {
  variant?: TextVariant;
  as?: 'p' | 'span' | 'h1' | 'h2' | 'h3';
  className?: string;
  children: ReactNode;
}

export function Text({
  variant = TextVariant.BODY,
  as = 'p',
  className = '',
  children,
}: TextProps) {
  const Tag = as;
  return <Tag className={`${VARIANT_CLASSES[variant]} ${className}`.trim()}>{children}</Tag>;
}
