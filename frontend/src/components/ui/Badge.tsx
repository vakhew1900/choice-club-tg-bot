import type { ReactNode } from 'react';

export const BadgeTone = {
  NEUTRAL: 'neutral',
  ACCENT: 'accent',
  SUCCESS: 'success',
  WARNING: 'warning',
} as const;
export type BadgeTone = (typeof BadgeTone)[keyof typeof BadgeTone];

const TONE_CLASSES: Record<BadgeTone, string> = {
  neutral: 'bg-black/5 text-[var(--app-hint)]',
  accent: 'bg-[var(--app-accent)]/15 text-[var(--app-accent)]',
  success: 'bg-green-500/15 text-[var(--app-success)]',
  warning: 'bg-amber-500/15 text-[var(--app-warning)]',
};

interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
}

export function Badge({ tone = BadgeTone.NEUTRAL, children }: BadgeProps) {
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${TONE_CLASSES[tone]}`}>
      {children}
    </span>
  );
}
