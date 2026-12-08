import { useState, type FormEvent } from 'react';
import {
  ArrowRightIcon,
  CalendarIcon,
  CrownIcon,
  PlusIcon,
  UsersIcon,
} from '../components/icons/Icons';
import { Badge, BadgeTone } from '../components/ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Modal } from '../components/ui/Modal';
import { Text, TextVariant } from '../components/ui/Text';
import { FieldLimit, RoomRole } from '../constants/domain';
import { useRooms } from '../hooks/useRooms';

interface RoomsPageProps {
  onOpenRoom: (roomId: number) => void;
}

export function RoomsPage({ onOpenRoom }: RoomsPageProps) {
  const { data, loading, error, createRoom, joinRoom } = useRooms();
  const [createOpen, setCreateOpen] = useState(false);
  const [joinOpen, setJoinOpen] = useState(false);
  const [roomName, setRoomName] = useState('');
  const [inviteToken, setInviteToken] = useState('');
  const [actionError, setActionError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    if (!roomName.trim()) return;
    setSubmitting(true);
    setActionError(null);
    try {
      const created = await createRoom(roomName.trim());
      setRoomName('');
      setCreateOpen(false);
      onOpenRoom(created.id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось создать комнату');
    } finally {
      setSubmitting(false);
    }
  };

  const handleJoin = async (e: FormEvent) => {
    e.preventDefault();
    const cleaned = inviteToken.trim().replace(/^.*start=room_/, '');
    if (!cleaned) return;
    setSubmitting(true);
    setActionError(null);
    try {
      const joined = await joinRoom(cleaned);
      setInviteToken('');
      setJoinOpen(false);
      onOpenRoom(joined.id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось войти по приглашению');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <div>
          <Text as="h1" variant={TextVariant.TITLE}>
            Мои комнаты
          </Text>
          {data && (
            <Text variant={TextVariant.CAPTION}>
              Админ: {data.admin_rooms_count}/{data.max_admin_rooms} · Всего:{' '}
              {data.member_rooms_count}/{data.max_member_rooms}
            </Text>
          )}
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant={ButtonVariant.SECONDARY}
            size={ButtonSize.SM}
            onClick={() => {
              setActionError(null);
              setJoinOpen(true);
            }}
          >
            Войти
          </Button>
          <Button
            size={ButtonSize.SM}
            onClick={() => {
              setActionError(null);
              setCreateOpen(true);
            }}
          >
            <PlusIcon size="sm" />
            Создать
          </Button>
        </div>
      </div>

      {error && (
        <Card className="border-[var(--app-danger)]">
          <Text className="text-[var(--app-danger)]">{error}</Text>
        </Card>
      )}

      {loading && !data ? (
        <Card>
          <Text variant={TextVariant.MUTED}>Загрузка комнат...</Text>
        </Card>
      ) : data && data.rooms.length === 0 ? (
        <Card className="text-center py-8 space-y-3">
          <Text variant={TextVariant.SUBTITLE}>Пока нет комнат</Text>
          <Text variant={TextVariant.MUTED}>
            Создайте свою комнату для книжного или киноклуба либо войдите по ссылке-приглашению.
          </Text>
          <Button
            onClick={() => {
              setActionError(null);
              setCreateOpen(true);
            }}
          >
            <PlusIcon size="sm" />
            Создать комнату
          </Button>
        </Card>
      ) : (
        <div className="space-y-3">
          {data?.rooms.map((room) => (
            <Card key={room.id} onClick={() => onOpenRoom(room.id)}>
              <div className="flex items-center justify-between gap-3">
                <div className="space-y-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <Text as="h2" variant={TextVariant.SUBTITLE} className="truncate">
                      {room.name}
                    </Text>
                    <Badge tone={room.my_role === RoomRole.ADMIN ? BadgeTone.ACCENT : BadgeTone.NEUTRAL}>
                      {room.my_role === RoomRole.ADMIN && <CrownIcon size="sm" />}
                      {room.my_role === RoomRole.ADMIN ? 'Админ' : 'Участник'}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-4 text-xs text-[var(--app-hint)]">
                    <span className="inline-flex items-center gap-1">
                      <UsersIcon size="sm" />
                      {room.member_count}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <CalendarIcon size="sm" />
                      {room.event_count} мероприятий
                    </span>
                  </div>
                </div>
                <ArrowRightIcon size="md" className="text-[var(--app-hint)]" />
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={createOpen} title="Новая комната" onClose={() => setCreateOpen(false)}>
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="space-y-1">
            <label className="block text-sm font-medium">Название комнаты</label>
            <input
              type="text"
              required
              maxLength={FieldLimit.ROOM_NAME}
              value={roomName}
              onChange={(e) => setRoomName(e.target.value)}
              placeholder="Например, Книжный клуб по четвергам"
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
            <Text variant={TextVariant.CAPTION}>
              {roomName.length}/{FieldLimit.ROOM_NAME}
            </Text>
          </div>
          {actionError && <Text className="text-[var(--app-danger)]">{actionError}</Text>}
          <Button type="submit" fullWidth disabled={submitting || !roomName.trim()}>
            Создать комнату
          </Button>
        </form>
      </Modal>

      <Modal open={joinOpen} title="Войти по приглашению" onClose={() => setJoinOpen(false)}>
        <form onSubmit={handleJoin} className="space-y-4">
          <div className="space-y-1">
            <label className="block text-sm font-medium">Токен или ссылка-приглашение</label>
            <input
              type="text"
              required
              value={inviteToken}
              onChange={(e) => setInviteToken(e.target.value)}
              placeholder="Вставьте токен или ссылку t.me/...?start=room_..."
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>
          {actionError && <Text className="text-[var(--app-danger)]">{actionError}</Text>}
          <Button type="submit" fullWidth disabled={submitting || !inviteToken.trim()}>
            Вступить в комнату
          </Button>
        </form>
      </Modal>
    </div>
  );
}
