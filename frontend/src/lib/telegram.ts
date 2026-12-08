import { DEV_PROFILES, type DevProfile, StorageKey } from '../constants/domain';

interface TelegramBackButton {
  show(): void;
  hide(): void;
  onClick(callback: () => void): void;
  offClick(callback: () => void): void;
}

interface TelegramWebApp {
  initData?: string;
  ready(): void;
  expand(): void;
  openTelegramLink?(url: string): void;
  BackButton?: TelegramBackButton;
}

interface TelegramWindow extends Window {
  Telegram?: {
    WebApp?: TelegramWebApp;
  };
}

export function getTelegramWebApp(): TelegramWebApp | null {
  if (typeof window === 'undefined') {
    return null;
  }
  const tgWindow = window as TelegramWindow;
  return tgWindow.Telegram?.WebApp ?? null;
}

export function initTelegramWebApp(): void {
  const webApp = getTelegramWebApp();
  if (!webApp) {
    return;
  }
  webApp.ready();
  webApp.expand();
}

export function getTelegramInitData(): string {
  return getTelegramWebApp()?.initData ?? '';
}

export function isTelegramEnvironment(): boolean {
  return getTelegramInitData().length > 0;
}

export function getActiveDevProfile(): DevProfile {
  if (typeof window === 'undefined') {
    return DEV_PROFILES[0];
  }
  const raw = window.localStorage.getItem(StorageKey.DEV_USER_ID);
  const parsed = raw ? Number.parseInt(raw, 10) : NaN;
  return DEV_PROFILES.find((profile) => profile.id === parsed) ?? DEV_PROFILES[0];
}

export function setActiveDevProfileId(userId: number): void {
  if (typeof window !== 'undefined') {
    window.localStorage.setItem(StorageKey.DEV_USER_ID, String(userId));
  }
}

export function syncTelegramBackButton(visible: boolean, onBack: () => void): () => void {
  const backButton = getTelegramWebApp()?.BackButton;
  if (!backButton) {
    return () => {};
  }
  if (visible) {
    backButton.show();
    backButton.onClick(onBack);
  } else {
    backButton.hide();
  }
  return () => {
    backButton.offClick(onBack);
  };
}

export async function copyToClipboard(text: string): Promise<boolean> {
  if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      return false;
    }
  }
  return false;
}

export function getBrowserTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
  } catch {
    return 'UTC';
  }
}

export function formatLocalDateTime(isoString: string | null | undefined): string {
  if (!isoString) {
    return 'Дата не назначена';
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return 'Дата не назначена';
  }
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export function toDateTimeLocalValue(isoString: string | null | undefined): string {
  if (!isoString) {
    return '';
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return '';
  }
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}
