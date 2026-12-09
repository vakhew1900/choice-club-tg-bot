import { useState, type FormEvent } from 'react';
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  CalendarIcon,
  CopyIcon,
  PlusIcon,
  SettingsIcon,
  TrophyIcon,
} from '../components/icons/Icons';
import { Badge, BadgeTone } from '../components/ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { IconButton } from '../components/ui/IconButton';
import { Modal } from '../components/ui/Modal';
import { Text, TextVariant } from '../components/ui/Text';
import {
  EVENT_STATUS_LABELS,
  EventStatus,
  FieldLimit,
  RoomRole,
  SELECTION_MODE_LABELS,
} from '../constants/domain';
import { useRoomDetail } from '../hooks/useRoomDetail';
import { copyToClipboard, formatLocalDateTime, getBrowserTimezone } from '../lib/telegram';

interface RoomPageProps {
  roomId: string;
  onBack: () => void;
  onOpenSettings: () => void;
  onOpenEvent: (eventId: string) => void;
}

export function RoomPage({ roomId, onBack, onOpenSettings, onOpenEvent }: RoomPageProps) {
  const { room, events, loading, error, createEvent } = useRoomDetail(roomId);
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [scheduledLocal, setScheduledLocal] = useState('');
  const [maxPerUser, setMaxPerUser] = useState<number>(FieldLimit.DEFAULT_PROPOSALS_PER_USER);
  const [maxTotal, setMaxTotal] = useState<number>(FieldLimit.DEFAULT_TOTAL_PROPOSALS);
  const [directWinner, setDirectWinner] = useState('');
  const [copiedNotice, setCopiedNotice] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const isAdmin = room?.my_role === RoomRole.ADMIN;

  const handleCopyInvite = async () => {
    if (!room?.invite_token) return;
    const ok = await copyToClipboard(room.invite_token);
    if (ok) {
      setCopiedNotice(true);
      setTimeout(() => setCopiedNotice(false), 2000);
    }
  };

  const handleCreateEvent = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    setSubmitting(true);
    setActionError(null);
    try {
      const scheduledIso = scheduledLocal ? new Date(scheduledLocal).toISOString() : null;
      const created = await createEvent({
        title: title.trim(),
        description: description.trim() || null,
        scheduled_at: scheduledIso,
        timezone: getBrowserTimezone(),
        max_proposals_per_user: maxPerUser,
        max_total_proposals: maxTotal,
        direct_winner_title: directWinner.trim() || null,
      });
      setTitle('');
      setDescription('');
      setScheduledLocal('');
      setDirectWinner('');
      setCreateOpen(false);
      onOpenEvent(created.id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось создать мероприятие');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !room) {
    return (
      <Card>
        <Text variant={TextVariant.MUTED}>Загрузка комнаты...</Text>
      </Card>
    );
  }

  if (error || !room) {
    return (
      <Card className="space-y-3">
        <Text className="text-[var(--app-danger)]">{error ?? 'Комната не найдена'}</Text>
        <Button variant={ButtonVariant.SECONDARY} onClick={onBack}>
          К списку комнат
        </Button>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <IconButton label="Назад" onClick={onBack}>
            <ArrowLeftIcon size="md" />
          </IconButton>
          <div className="min-w-0">
            <Text as="h1" variant={TextVariant.TITLE} className="truncate">
              {room.name}
            </Text>
            <Text variant={TextVariant.CAPTION}>
              Участники: {room.member_count}/{room.max_members} · Мероприятия: {room.event_count}/
              {room.max_events}
            </Text>
          </div>
        </div>
        <IconButton label="Настройки и участники" onClick={onOpenSettings}>
          <SettingsIcon size="md" />
        </IconButton>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {isAdmin && room.invite_token && (
          <Button variant={ButtonVariant.SECONDARY} size={ButtonSize.SM} onClick={handleCopyInvite}>
            <CopyIcon size="sm" />
            {copiedNotice ? 'Токен скопирован' : 'Пригласить (токен)'}
          </Button>
        )}
        {isAdmin && (
          <Button
            size={ButtonSize.SM}
            onClick={() => {
              setActionError(null);
              setCreateOpen(true);
            }}
          >
            <PlusIcon size="sm" />
            Новое мероприятие
          </Button>
        )}
      </div>

      {events.length === 0 ? (
        <Card className="text-center py-8 space-y-2">
          <Text variant={TextVariant.SUBTITLE}>Мероприятий пока нет</Text>
          <Text variant={TextVariant.MUTED}>
            {isAdmin
              ? 'Создайте первое мероприятие, чтобы собирать варианты и выбрать победителя.'
              : 'Ожидайте, пока администратор создаст первое мероприятие.'}
          </Text>
        </Card>
      ) : (
        <div className="space-y-3">
          {events.map((ev) => {
            const statusTone =
              ev.status === EventStatus.DECIDED
                ? BadgeTone.SUCCESS
                : ev.status === EventStatus.SELECTING
                  ? BadgeTone.WARNING
                  : BadgeTone.ACCENT;

            return (
              <Card key={ev.id} onClick={() => onOpenEvent(ev.id)}>
                <div className="flex items-center justify-between gap-3">
                  <div className="space-y-1.5 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <Text as="h2" variant={TextVariant.SUBTITLE} className="truncate">
                        {ev.title}
                      </Text>
                      <Badge tone={statusTone}>{EVENT_STATUS_LABELS[ev.status]}</Badge>
                      {ev.selection_mode && ev.status === EventStatus.SELECTING && (
                        <Badge tone={BadgeTone.NEUTRAL}>
                          {SELECTION_MODE_LABELS[ev.selection_mode]}
                        </Badge>
                      )}
                    </div>
                    <div className="flex items-center gap-3 text-xs text-[var(--app-hint)] flex-wrap">
                      <span className="inline-flex items-center gap-1">
                        <CalendarIcon size="sm" />
                        {formatLocalDateTime(ev.scheduled_at)}
                      </span>
                      <span>Вариантов: {ev.proposal_count}</span>
                    </div>
                    {ev.winner_title && (
                      <div className="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--app-success)]">
                        <TrophyIcon size="sm" />
                        {ev.winner_title}
                      </div>
                    )}
                  </div>
                  <ArrowRightIcon size="md" className="text-[var(--app-hint)]" />
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Modal open={createOpen} title="Новое мероприятие" onClose={() => setCreateOpen(false)}>
        <form onSubmit={handleCreateEvent} className="space-y-3">
          <div className="space-y-1">
            <label className="block text-sm font-medium">Название</label>
            <input
              type="text"
              required
              maxLength={FieldLimit.EVENT_TITLE}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Например, Декабрьская книга"
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-1">
            <label className="block text-sm font-medium">Описание (опционально)</label>
            <textarea
              rows={2}
              maxLength={FieldLimit.EVENT_DESCRIPTION}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Тема, пожелания, место встречи..."
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-1">
            <label className="block text-sm font-medium">Дата и время (опционально)</label>
            <input
              type="datetime-local"
              value={scheduledLocal}
              onChange={(e) => setScheduledLocal(e.target.value)}
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="block text-xs font-medium">Вариантов на участника</label>
              <input
                type="number"
                min={1}
                max={FieldLimit.MAX_PROPOSALS_PER_USER_CAP}
                value={maxPerUser}
                onChange={(e) => setMaxPerUser(Number(e.target.value))}
                className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium">Общий лимит вариантов</label>
              <input
                type="number"
                min={2}
                max={FieldLimit.MAX_TOTAL_PROPOSALS_CAP}
                value={maxTotal}
                onChange={(e) => setMaxTotal(Number(e.target.value))}
                className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="space-y-1 pt-1 border-t border-[var(--app-border)]">
            <label className="block text-sm font-medium">
              Прямой выбор админа (опционально)
            </label>
            <input
              type="text"
              maxLength={FieldLimit.PROPOSAL_TITLE}
              value={directWinner}
              onChange={(e) => setDirectWinner(e.target.value)}
              placeholder="Если заполнить, победитель зафиксируется сразу"
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>

          {actionError && <Text className="text-[var(--app-danger)]">{actionError}</Text>}
          <Button type="submit" fullWidth disabled={submitting || !title.trim()}>
            Создать мероприятие
          </Button>
        </form>
      </Modal>
    </div>
  );
}
