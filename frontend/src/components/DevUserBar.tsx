import { DEV_PROFILES } from '../constants/domain';
import { getActiveDevProfile, isTelegramEnvironment, setActiveDevProfileId } from '../lib/telegram';
import { Text, TextVariant } from './ui/Text';

interface DevUserBarProps {
  onProfileChange: () => void;
}

export function DevUserBar({ onProfileChange }: DevUserBarProps) {
  if (isTelegramEnvironment()) {
    return null;
  }

  const active = getActiveDevProfile();

  return (
    <div className="mb-3 rounded-xl border border-dashed border-[var(--app-border)] bg-[var(--app-surface)] px-3 py-2 flex flex-wrap items-center justify-between gap-2">
      <Text variant={TextVariant.CAPTION} as="span">
        Dev-режим (пользователь):
      </Text>
      <div className="flex items-center gap-1.5">
        {DEV_PROFILES.map((profile) => {
          const selected = profile.id === active.id;
          return (
            <button
              key={profile.id}
              type="button"
              onClick={() => {
                setActiveDevProfileId(profile.id);
                onProfileChange();
              }}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium cursor-pointer transition ${
                selected
                  ? 'bg-[var(--app-accent)] text-[var(--app-accent-text)]'
                  : 'bg-black/5 text-[var(--app-text)] hover:bg-black/10'
              }`}
            >
              {profile.firstName}
            </button>
          );
        })}
      </div>
    </div>
  );
}
