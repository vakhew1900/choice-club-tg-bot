import { useState, type FormEvent } from 'react';
import {
  ArrowLeftIcon,
  CalendarIcon,
  CheckIcon,
  CrownIcon,
  PlusIcon,
  SwordsIcon,
  TrashIcon,
  TrophyIcon,
  UsersIcon,
  VoteIcon,
  WheelIcon,
} from '../components/icons/Icons';
import { PikucoBracket } from '../components/selection/PikucoBracket';
import { VotingPanel } from '../components/selection/VotingPanel';
import { WheelOfFortune } from '../components/selection/WheelOfFortune';
import { Badge, BadgeTone } from '../components/ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { IconButton, IconButtonTone } from '../components/ui/IconButton';
import { Modal } from '../components/ui/Modal';
import { Text, TextVariant } from '../components/ui/Text';
import {
  EVENT_STATUS_LABELS,
  EventStatus,
  FieldLimit,
  RoomRole,
  SELECTION_MODE_LABELS,
  SelectionMode,
} from '../constants/domain';
import { useEventDetail } from '../hooks/useEventDetail';
import { formatLocalDateTime, getBrowserTimezone } from '../lib/telegram';

interface EventPageProps {
  eventId: number;
  onBack: () => void;
  onDeleted: () => void;
}

export function EventPage({ eventId, onBack, onDeleted }: EventPageProps) {
  const {
    me,
    event,
    loading,
    error,
    updateEvent,
    deleteEvent,
    addProposal,
    deleteProposal,
    changeMode,
    vote,
    submitPikuco,
    decide,
  } = useEventDetail(eventId);

  const [proposalTitle, setProposalTitle] = useState('');
  const [proposalComment, setProposalComment] = useState('');
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const [scheduleInput, setScheduleInput] = useState('');
  const [directModalOpen, setDirectModalOpen] = useState(false);
  const [directTitle, setDirectTitle] = useState('');
  const [actionError, setActionError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (loading && !event) {
    return (
      <Card>
        <Text variant={TextVariant.MUTED}>Загрузка мероприятия...</Text>
      </Card>
    );
  }

  if (error || !event) {
    return (
      <Card className="space-y-3">
        <Text className="text-[var(--app-danger)]">{error ?? 'Мероприятие не найдено'}</Text>
        <Button variant={ButtonVariant.SECONDARY} onClick={onBack}>
          Назад
        </Button>
      </Card>
    );
  }

  const isAdmin = event.my_role === RoomRole.ADMIN;
  const myProposalsCount = event.proposals.filter((p) => p.author_id === me?.id).length;

  const handleAddProposal = async (e: FormEvent) => {
    e.preventDefault();
    if (!proposalTitle.trim()) return;
    setSubmitting(true);
    setActionError(null);
    try {
      await addProposal(proposalTitle.trim(), proposalComment.trim() || null);
      setProposalTitle('');
      setProposalComment('');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось добавить вариант');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteProposal = async (proposalId: number) => {
    setActionError(null);
    try {
      await deleteProposal(proposalId);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось удалить вариант');
    }
  };

  const handleSaveSchedule = async (e: FormEvent) => {
    e.preventDefault();
    setActionError(null);
    try {
      await updateEvent({
        scheduled_at: scheduleInput ? new Date(scheduleInput).toISOString() : null,
        timezone: getBrowserTimezone(),
      });
      setScheduleOpen(false);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось обновить дату');
    }
  };

  const handleClearSchedule = async () => {
    setActionError(null);
    try {
      await updateEvent({ scheduled_at: null });
      setScheduleInput('');
      setScheduleOpen(false);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось удалить дату');
    }
  };

  const handleStartMode = async (mode: SelectionMode) => {
    if (
      event.status === EventStatus.SELECTING &&
      event.selection_mode !== mode &&
      !window.confirm('Смена режима очистит текущие голоса и результаты. Продолжить?')
    ) {
      return;
    }
    setActionError(null);
    try {
      await changeMode(EventStatus.SELECTING, mode);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось сменить режим');
    }
  };

  const handleReturnCollecting = async () => {
    if (!window.confirm('Вернуться к сбору вариантов? Текущие голоса и результаты будут сброшены.')) {
      return;
    }
    setActionError(null);
    try {
      await changeMode(EventStatus.COLLECTING, null);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось вернуть в сбор вариантов');
    }
  };

  const handleVote = async (proposalId: number) => {
    setActionError(null);
    try {
      await vote(proposalId);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось проголосовать');
    }
  };

  const handlePikucoSubmit = async (winnerProposalId: number, scores: Record<string, number>) => {
    setActionError(null);
    try {
      await submitPikuco(winnerProposalId, scores);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось отправить результат Pikuco');
    }
  };

  const handleDecideProposal = async (winnerProposalId: number) => {
    setActionError(null);
    try {
      await decide({ winnerProposalId });
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось зафиксировать победителя');
    }
  };

  const handleDirectDecide = async (e: FormEvent) => {
    e.preventDefault();
    if (!directTitle.trim()) return;
    setActionError(null);
    try {
      await decide({ directWinnerTitle: directTitle.trim() });
      setDirectTitle('');
      setDirectModalOpen(false);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось зафиксировать решение');
    }
  };

  const handleDeleteEvent = async () => {
    setActionError(null);
    try {
      await deleteEvent();
      onDeleted();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось удалить мероприятие');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2 min-w-0">
          <IconButton label="Назад" onClick={onBack}>
            <ArrowLeftIcon size="md" />
          </IconButton>
          <div className="min-w-0 space-y-1">
            <Text as="h1" variant={TextVariant.TITLE} className="break-words">
              {event.title}
            </Text>
            <div className="flex items-center gap-2 flex-wrap">
              <Badge
                tone={
                  event.status === EventStatus.DECIDED
                    ? BadgeTone.SUCCESS
                    : event.status === EventStatus.SELECTING
                      ? BadgeTone.WARNING
                      : BadgeTone.ACCENT
                }
              >
                {EVENT_STATUS_LABELS[event.status]}
              </Badge>
              {event.selection_mode && event.status === EventStatus.SELECTING && (
                <Badge tone={BadgeTone.NEUTRAL}>
                  {SELECTION_MODE_LABELS[event.selection_mode]}
                </Badge>
              )}
            </div>
          </div>
        </div>

        {isAdmin && (
          <IconButton
            label="Удалить мероприятие"
            tone={IconButtonTone.DANGER}
            onClick={handleDeleteEvent}
          >
            <TrashIcon size="md" />
          </IconButton>
        )}
      </div>

      {actionError && (
        <Card className="border-[var(--app-danger)]">
          <Text className="text-[var(--app-danger)]">{actionError}</Text>
        </Card>
      )}

      <Card className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <div className="inline-flex items-center gap-2 text-sm">
            <CalendarIcon size="sm" className="text-[var(--app-hint)]" />
            <span>{formatLocalDateTime(event.scheduled_at)}</span>
          </div>
          {isAdmin && (
            <Button
              variant={ButtonVariant.SECONDARY}
              size={ButtonSize.SM}
              onClick={() => {
                setScheduleInput(
                  event.scheduled_at
                    ? new Date(event.scheduled_at).toISOString().slice(0, 16)
                    : '',
                );
                setScheduleOpen(true);
              }}
            >
              Изменить дату
            </Button>
          )}
        </div>
        {event.description && <Text variant={TextVariant.MUTED}>{event.description}</Text>}
      </Card>

      {event.status === EventStatus.DECIDED && event.winner_title && (
        <Card className="border-[var(--app-success)] bg-green-500/10 space-y-1">
          <div className="inline-flex items-center gap-2 text-[var(--app-success)] font-semibold">
            <TrophyIcon size="md" />
            <span>Итоговый выбор</span>
          </div>
          <Text variant={TextVariant.TITLE}>{event.winner_title}</Text>
        </Card>
      )}

      {isAdmin && event.status !== EventStatus.DECIDED && (
        <Card className="space-y-3">
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Управление выбором (админ)
          </Text>
          <div className="grid grid-cols-3 gap-2">
            <Button
              variant={
                event.selection_mode === SelectionMode.VOTING
                  ? ButtonVariant.PRIMARY
                  : ButtonVariant.SECONDARY
              }
              size={ButtonSize.SM}
              onClick={() => handleStartMode(SelectionMode.VOTING)}
            >
              <VoteIcon size="sm" />
              Голос
            </Button>
            <Button
              variant={
                event.selection_mode === SelectionMode.PIKUCO
                  ? ButtonVariant.PRIMARY
                  : ButtonVariant.SECONDARY
              }
              size={ButtonSize.SM}
              onClick={() => handleStartMode(SelectionMode.PIKUCO)}
            >
              <SwordsIcon size="sm" />
              Pikuco
            </Button>
            <Button
              variant={
                event.selection_mode === SelectionMode.WHEEL
                  ? ButtonVariant.PRIMARY
                  : ButtonVariant.SECONDARY
              }
              size={ButtonSize.SM}
              onClick={() => handleStartMode(SelectionMode.WHEEL)}
            >
              <WheelIcon size="sm" />
              Колесо
            </Button>
          </div>
          <div className="flex flex-wrap gap-2">
            {event.status === EventStatus.SELECTING && (
              <Button
                variant={ButtonVariant.SECONDARY}
                size={ButtonSize.SM}
                onClick={handleReturnCollecting}
              >
                Вернуться к сбору
              </Button>
            )}
            <Button
              variant={ButtonVariant.SECONDARY}
              size={ButtonSize.SM}
              onClick={() => setDirectModalOpen(true)}
            >
              Задать итог напрямую
            </Button>
          </div>
        </Card>
      )}

      {event.status === EventStatus.SELECTING &&
        event.selection_mode === SelectionMode.VOTING && (
          <VotingPanel
            event={event}
            isAdmin={isAdmin}
            onVote={handleVote}
            onDecide={handleDecideProposal}
          />
        )}

      {event.status === EventStatus.SELECTING &&
        event.selection_mode === SelectionMode.PIKUCO && (
          <PikucoBracket
            event={event}
            isAdmin={isAdmin}
            onSubmitResult={handlePikucoSubmit}
            onDecide={handleDecideProposal}
          />
        )}

      {event.status === EventStatus.SELECTING &&
        event.selection_mode === SelectionMode.WHEEL && (
          <WheelOfFortune
            event={event}
            isAdmin={isAdmin}
            onDecide={handleDecideProposal}
          />
        )}

      <Card className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Предложения ({event.proposals.length}/{event.max_total_proposals})
          </Text>
          <Text variant={TextVariant.CAPTION}>
            Ваши: {myProposalsCount}/{event.max_proposals_per_user}
          </Text>
        </div>

        {event.status === EventStatus.COLLECTING && (
          <form onSubmit={handleAddProposal} className="space-y-2 pb-3 border-b border-[var(--app-border)]">
            <input
              type="text"
              required
              maxLength={FieldLimit.PROPOSAL_TITLE}
              value={proposalTitle}
              onChange={(e) => setProposalTitle(e.target.value)}
              placeholder="Название книги, фильма или идеи"
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
            <input
              type="text"
              maxLength={FieldLimit.PROPOSAL_COMMENT}
              value={proposalComment}
              onChange={(e) => setProposalComment(e.target.value)}
              placeholder="Комментарий (опционально)"
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
            <Button
              type="submit"
              size={ButtonSize.SM}
              fullWidth
              disabled={submitting || !proposalTitle.trim()}
            >
              <PlusIcon size="sm" />
              Добавить вариант
            </Button>
          </form>
        )}

        {event.proposals.length === 0 ? (
          <Text variant={TextVariant.MUTED}>Вариантов пока нет.</Text>
        ) : (
          <div className="space-y-2">
            {event.proposals.map((proposal) => {
              const canDelete =
                event.status === EventStatus.COLLECTING &&
                (isAdmin || proposal.author_id === me?.id);
              return (
                <div
                  key={proposal.id}
                  className="rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] p-3 flex items-start justify-between gap-2"
                >
                  <div className="min-w-0 space-y-0.5">
                    <Text className="font-medium break-words">{proposal.title}</Text>
                    {proposal.comment && (
                      <Text variant={TextVariant.MUTED} className="break-words">
                        {proposal.comment}
                      </Text>
                    )}
                    <Text variant={TextVariant.CAPTION}>Предложил(а): {proposal.author_name}</Text>
                  </div>
                  {canDelete && (
                    <IconButton
                      label="Удалить вариант"
                      tone={IconButtonTone.DANGER}
                      onClick={() => handleDeleteProposal(proposal.id)}
                    >
                      <TrashIcon size="sm" />
                    </IconButton>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </Card>

      <Card className="space-y-2">
        <div className="flex items-center gap-2">
          <UsersIcon size="sm" className="text-[var(--app-hint)]" />
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Участники ({event.participants.length})
          </Text>
        </div>
        <div className="divide-y divide-[var(--app-border)]">
          {event.participants.map((p) => (
            <div key={p.user_id} className="py-2 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <Text as="span" className="truncate">
                  {p.first_name} {p.last_name ?? ''}
                </Text>
                {p.role === RoomRole.ADMIN && (
                  <CrownIcon size="sm" className="text-[var(--app-accent)]" />
                )}
              </div>
              <div className="flex items-center gap-1.5 shrink-0">
                {event.selection_mode === SelectionMode.VOTING && p.has_voted && (
                  <Badge tone={BadgeTone.SUCCESS}>
                    <CheckIcon size="sm" />
                    Проголосовал(а)
                  </Badge>
                )}
                {event.selection_mode === SelectionMode.PIKUCO && p.has_completed_pikuco && (
                  <Badge tone={BadgeTone.SUCCESS}>
                    <CheckIcon size="sm" />
                    Прошёл(ла)
                  </Badge>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Modal open={scheduleOpen} title="Дата и время мероприятия" onClose={() => setScheduleOpen(false)}>
        <form onSubmit={handleSaveSchedule} className="space-y-3">
          <input
            type="datetime-local"
            value={scheduleInput}
            onChange={(e) => setScheduleInput(e.target.value)}
            className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
          />
          <div className="flex gap-2">
            <Button type="submit" fullWidth>
              Сохранить
            </Button>
            {event.scheduled_at && (
              <Button variant={ButtonVariant.DANGER} onClick={handleClearSchedule}>
                Удалить
              </Button>
            )}
          </div>
        </form>
      </Modal>

      <Modal
        open={directModalOpen}
        title="Прямой выбор победителя"
        onClose={() => setDirectModalOpen(false)}
      >
        <form onSubmit={handleDirectDecide} className="space-y-3">
          <Text variant={TextVariant.MUTED}>
            Зафиксировать итоговое решение напрямую, минуя голосование и режимы выбора.
          </Text>
          <input
            type="text"
            required
            maxLength={FieldLimit.PROPOSAL_TITLE}
            value={directTitle}
            onChange={(e) => setDirectTitle(e.target.value)}
            placeholder="Итоговое название"
            className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
          />
          <Button type="submit" fullWidth disabled={!directTitle.trim()}>
            Зафиксировать
          </Button>
        </form>
      </Modal>
    </div>
  );
}
