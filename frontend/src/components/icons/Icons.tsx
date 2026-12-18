import type { ReactNode } from 'react';

export const IconSize = {
  SM: 'sm',
  MD: 'md',
  LG: 'lg',
} as const;
export type IconSize = (typeof IconSize)[keyof typeof IconSize];

const ICON_SIZE_CLASSES: Record<IconSize, string> = {
  sm: 'w-4 h-4',
  md: 'w-5 h-5',
  lg: 'w-6 h-6',
};

export interface IconProps {
  size?: IconSize;
  className?: string;
}

function SvgBase({
  size = IconSize.MD,
  className = '',
  children,
}: IconProps & { children: ReactNode }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={`${ICON_SIZE_CLASSES[size]} shrink-0 ${className}`.trim()}
    >
      {children}
    </svg>
  );
}

export function PlusIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M12 5v14M5 12h14" />
    </SvgBase>
  );
}

export function CloseIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M18 6 6 18M6 6l12 12" />
    </SvgBase>
  );
}

export function TrashIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6" />
    </SvgBase>
  );
}

export function SettingsIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.08a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.08a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z" />
    </SvgBase>
  );
}

export function CopyIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <rect x="9" y="9" width="13" height="13" rx="2" />
      <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
    </SvgBase>
  );
}

export function RefreshIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M21 12a9 9 0 1 1-2.64-6.36L21 8" />
      <path d="M21 3v5h-5" />
    </SvgBase>
  );
}

export function ArrowLeftIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M19 12H5M12 19l-7-7 7-7" />
    </SvgBase>
  );
}

export function ArrowRightIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M5 12h14M12 5l7 7-7 7" />
    </SvgBase>
  );
}

export function CheckIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M20 6 9 17l-5-5" />
    </SvgBase>
  );
}

export function CrownIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="m2 18 2-10 5 4 3-6 3 6 5-4 2 10H2Z" />
    </SvgBase>
  );
}

export function CalendarIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <rect x="3" y="4" width="18" height="18" rx="2" />
      <path d="M16 2v4M8 2v4M3 10h18" />
    </SvgBase>
  );
}

export function TrophyIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M6 9H4a2 2 0 0 1-2-2V5h4M18 9h2a2 2 0 0 0 2-2V5h-4M6 4h12v6a6 6 0 0 1-12 0V4ZM12 16v4M8 20h8" />
    </SvgBase>
  );
}

export function UsersIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
    </SvgBase>
  );
}

export function VoteIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="m9 12 2 2 4-4" />
      <rect x="3" y="4" width="18" height="16" rx="2" />
    </SvgBase>
  );
}

export function SwordsIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="m14.5 17.5-10-10V4h3.5l10 10M13 19l6-6M16 16l4 4M9.5 17.5l10-10V4H16l-10 10M11 19l-6-6M8 16l-4 4" />
    </SvgBase>
  );
}

export function WheelIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="2" />
      <path d="M12 3v7M12 14v7M3 12h7M14 12h7" />
    </SvgBase>
  );
}

export function LogoutIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9" />
    </SvgBase>
  );
}

export function ClockIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </SvgBase>
  );
}

export function BellIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
      <path d="M13.73 21a2 2 0 0 1-3.46 0" />
    </SvgBase>
  );
}

export function ChevronLeftIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="m15 18-6-6 6-6" />
    </SvgBase>
  );
}

export function ChevronRightIcon(props: IconProps) {
  return (
    <SvgBase {...props}>
      <path d="m9 18 6-6-6-6" />
    </SvgBase>
  );
}
