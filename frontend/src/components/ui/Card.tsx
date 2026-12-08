import type { ReactNode } from 'react';

interface CardProps {
  className?: string;
  onClick?: () => void;
  children: ReactNode;
}

export function Card({ className = '', onClick, children }: CardProps) {
  const interactive = onClick
    ? 'cursor-pointer hover:border-[var(--app-accent)] transition'
    : '';
  return (
    <div
      onClick={onClick}
      className={`rounded-2xl bg-[var(--app-surface)] border border-[var(--app-border)] p-4 ${interactive} ${className}`.trim()}
    >
      {children}
    </div>
  );
}
