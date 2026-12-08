import type { ReactNode } from 'react';
import { CloseIcon } from '../icons/Icons';
import { IconButton } from './IconButton';
import { Text, TextVariant } from './Text';

interface ModalProps {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}

export function Modal({ open, title, onClose, children }: ModalProps) {
  if (!open) {
    return null;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-black/50 p-3"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="w-full max-w-md rounded-2xl bg-[var(--app-surface)] p-4 shadow-xl border border-[var(--app-border)] max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between gap-2 pb-3 border-b border-[var(--app-border)]">
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            {title}
          </Text>
          <IconButton label="Закрыть" onClick={onClose}>
            <CloseIcon size="md" />
          </IconButton>
        </div>
        <div className="pt-4">{children}</div>
      </div>
    </div>
  );
}
