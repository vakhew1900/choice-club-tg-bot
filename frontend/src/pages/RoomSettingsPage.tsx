import { useState, type FormEvent } from 'react';
import {
  ArrowLeftIcon,
  CopyIcon,
  CrownIcon,
  LogoutIcon,
  RefreshIcon,
  TrashIcon,
} from '../components/icons/Icons';
import { Badge, BadgeTone } from '../components/ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { IconButton, IconButtonTone } from '../components/ui/IconButton';
import { Text, TextVariant } from '../components/ui/Text';
import { FieldLimit, RoomRole } from '../constants/domain';
import { useRoomDetail } from '../hooks/useRoomDetail';
import { copyToClipboard } from '../lib/telegram';

interface RoomSettingsPageProps {
  roomId: string;
  onBack: () => void;
  onRoomExited: () => void;
}

export function RoomSettingsPage({ roomId, onBack, onRoomExited }: RoomSettingsPageProps) {
  const {
    me,
    room,
    loading,
    error,
    renameRoom,
    rotateInvite,
    updateRole,
    kickMember,
    leaveRoom,
    deleteRoom,
  } = useRoomDetail(roomId);

  const [newName, setNewName] = useState('');
  const [actionError, setActionError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  if (loading && !room) {
    return (
      <Card>
        <Text variant={TextVariant.MUTED}>Загрузка настроек...</Text>
      </Card>
    );
  }

  if (error || !room) {
    return (
      <Card className="space-y-3">
        <Text className="text-[var(--app-danger)]">{error ?? 'Комната не найдена'}</Text>
        <Button variant={ButtonVariant.SECONDARY} onClick={onBack}>
          Назад
        </Button>
      </Card>
    );
  }

  const isAdmin = room.my_role === RoomRole.ADMIN;

  const handleRename = async (e: FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    setActionError(null);
    try {
      await renameRoom(newName.trim());
      setNewName('');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось переименовать комнату');
    }
  };

  const handleRotate = async () => {
    setActionError(null);
    try {
      await rotateInvite();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось обновить ссылку');
    }
  };

  const handleCopy = async () => {
    if (!room.invite_token) return;
    const ok = await copyToClipboard(room.invite_token);
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleRoleToggle = async (userId: string, currentRole: RoomRole) => {
    setActionError(null);
    try {
      const nextRole = currentRole === RoomRole.ADMIN ? RoomRole.MEMBER : RoomRole.ADMIN;
      await updateRole(userId, nextRole);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось изменить роль');
    }
  };

  const handleKick = async (userId: string) => {
    setActionError(null);
    try {
      await kickMember(userId);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось удалить участника');
    }
  };

  const handleLeave = async () => {
    setActionError(null);
    try {
      await leaveRoom();
      onRoomExited();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось выйти из комнаты');
    }
  };

  const handleDeleteRoom = async () => {
    setActionError(null);
    try {
      await deleteRoom();
      onRoomExited();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось удалить комнату');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <IconButton label="Назад" onClick={onBack}>
          <ArrowLeftIcon size="md" />
        </IconButton>
        <div>
          <Text as="h1" variant={TextVariant.TITLE}>
            Настройки комнаты
          </Text>
          <Text variant={TextVariant.CAPTION}>{room.name}</Text>
        </div>
      </div>

      {actionError && (
        <Card className="border-[var(--app-danger)]">
          <Text className="text-[var(--app-danger)]">{actionError}</Text>
        </Card>
      )}

      {isAdmin && (
        <Card className="space-y-3">
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Переименовать комнату
          </Text>
          <form onSubmit={handleRename} className="flex gap-2">
            <input
              type="text"
              maxLength={FieldLimit.ROOM_NAME}
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder={room.name}
              className="flex-1 rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
            <Button type="submit" size={ButtonSize.SM} disabled={!newName.trim()}>
              Сохранить
            </Button>
          </form>
        </Card>
      )}

      {isAdmin && room.invite_token && (
        <Card className="space-y-3">
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Приглашение в комнату
          </Text>
          <div className="rounded-xl bg-[var(--app-bg)] px-3 py-2 text-xs font-mono break-all">
            room_{room.invite_token}
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant={ButtonVariant.SECONDARY} size={ButtonSize.SM} onClick={handleCopy}>
              <CopyIcon size="sm" />
              {copied ? 'Скопировано' : 'Скопировать токен'}
            </Button>
            <Button variant={ButtonVariant.SECONDARY} size={ButtonSize.SM} onClick={handleRotate}>
              <RefreshIcon size="sm" />
              Перегенерировать
            </Button>
          </div>
        </Card>
      )}

      <Card className="space-y-3">
        <Text as="h2" variant={TextVariant.SUBTITLE}>
          Участники ({room.member_count}/{room.max_members})
        </Text>
        <div className="divide-y divide-[var(--app-border)]">
          {room.members.map((member) => {
            const isSelf = me?.id === member.user_id;
            const memberIsAdmin = member.role === RoomRole.ADMIN;
            return (
              <div key={member.user_id} className="py-2.5 flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <Text as="span" className="font-medium truncate">
                      {member.first_name} {member.last_name ?? ''}
                    </Text>
                    {isSelf && <Badge tone={BadgeTone.NEUTRAL}>Вы</Badge>}
                    {memberIsAdmin && (
                      <Badge tone={BadgeTone.ACCENT}>
                        <CrownIcon size="sm" />
                        Админ
                      </Badge>
                    )}
                  </div>
                  {member.username && (
                    <Text variant={TextVariant.CAPTION}>@{member.username}</Text>
                  )}
                </div>

                {isAdmin && (
                  <div className="flex items-center gap-1.5 shrink-0">
                    <Button
                      variant={ButtonVariant.SECONDARY}
                      size={ButtonSize.SM}
                      onClick={() => handleRoleToggle(member.user_id, member.role)}
                    >
                      {memberIsAdmin ? 'Снять админа' : 'Сделать админом'}
                    </Button>
                    {!isSelf && (
                      <IconButton
                        label="Удалить участника"
                        tone={IconButtonTone.DANGER}
                        onClick={() => handleKick(member.user_id)}
                      >
                        <TrashIcon size="sm" />
                      </IconButton>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </Card>

      <Card className="space-y-2">
        <Button variant={ButtonVariant.SECONDARY} fullWidth onClick={handleLeave}>
          <LogoutIcon size="sm" />
          Выйти из комнаты
        </Button>
        {isAdmin && (
          <Button variant={ButtonVariant.DANGER} fullWidth onClick={handleDeleteRoom}>
            <TrashIcon size="sm" />
            Удалить комнату
          </Button>
        )}
      </Card>
    </div>
  );
}
