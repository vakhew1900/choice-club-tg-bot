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
import { TimeTab } from '../components/time/TimeTab';
import { Badge, BadgeTone } from '../components/ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { IconButton, IconButtonTone } from '../components/ui/IconButton';
import { Modal } from '../components/ui/Modal';
import { Text, TextVariant } from '../components/ui/Text';
import {
  EVENT_STATUS_LABELS,
  EventStatus,
  EventTab,
  FieldLimit,
  RoomRole,
  SELECTION_MODE_LABELS,
  SelectionMode,
} from '../constants/domain';
import { useEventDetail } from '../hooks/useEventDetail';
import { formatLocalDateTime, getBrowserTimezone, toDateTimeLocalValue } from '../lib/telegram';

interface EventPageProps {
  eventId: string;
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
    updateTimeConfig,
    addTimeAvailability,
    deleteTimeAvailability,
    changeTimeMode,
    castTimeVote,
    scheduleEventTime,
  } = useEventDetail(eventId);

  const [activeTab, setActiveTab] = useState<EventTab>(EventTab.TOPIC);
  const [proposalTitle, setProposalTitle] = useState('');
  const [proposalComment, setProposalComment] = useState('');
  const [editOpen, setEditOpen] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editDescription, setEditDescription] = useState('');
  const [editScheduleInput, setEditScheduleInput] = useState('');
  const [editMaxPerUser, setEditMaxPerUser] = useState<number>(FieldLimit.DEFAULT_PROPOSALS_PER_USER);
  const [editMaxTotal, setEditMaxTotal] = useState<number>(FieldLimit.DEFAULT_TOTAL_PROPOSALS);
  const [directModalOpen, setDirectModalOpen] = useState(false);
  const [directTitle, setDirectTitle] = useState('');
  const [selectedExistingWinnerId, setSelectedExistingWinnerId] = useState<string>('');
  const [actionError, setActionError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (loading && !event) {
    return (
      <Card>
        <Text variant={TextVariant.MUTED}>Загрузка...</Text>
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

  const handleDeleteProposal = async (proposalId: string) => {
    setActionError(null);
    try {
      await deleteProposal(proposalId);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось удалить вариант');
    }
  };

  const openEditModal = () => {
    setEditTitle(event.title);
    setEditDescription(event.description ?? '');
    setEditScheduleInput(toDateTimeLocalValue(event.scheduled_at));
    setEditMaxPerUser(event.max_proposals_per_user);
    setEditMaxTotal(event.max_total_proposals);
    setEditOpen(true);
  };

  const handleSaveEdit = async (e: FormEvent) => {
    e.preventDefault();
    if (!editTitle.trim()) return;
    setActionError(null);
    try {
      await updateEvent({
        title: editTitle.trim(),
        description: editDescription.trim() || null,
        scheduled_at: editScheduleInput ? new Date(editScheduleInput).toISOString() : null,
        timezone: getBrowserTimezone(),
        max_proposals_per_user: editMaxPerUser,
        max_total_proposals: editMaxTotal,
      });
      setEditOpen(false);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось обновить мероприятие');
    }
  };

  const handleClearSchedule = async () => {
    setActionError(null);
    try {
      await updateEvent({ scheduled_at: null });
      setEditScheduleInput('');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось удалить дату');
    }
  };

  const handleStartMode = async (mode: SelectionMode) => {
    if (
      event.status === EventStatus.SELECTING &&
      event.selection_mode !== mode &&
      !window.confirm('Смена режима сбросит текущие голоса. Продолжить?')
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
    if (!window.confirm('Вернуться к сбору? Текущие голоса сбросятся.')) {
      return;
    }
    setActionError(null);
    try {
      await changeMode(EventStatus.COLLECTING, null);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось вернуть в сбор вариантов');
    }
  };

  const handleVote = async (proposalId: string) => {
    setActionError(null);
    try {
      await vote(proposalId);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось проголосовать');
    }
  };

  const handlePikucoSubmit = async (winnerProposalId: string, scores: Record<string, number>) => {
    setActionError(null);
    try {
      await submitPikuco(winnerProposalId, scores);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось отправить результат Pikuco');
    }
  };

  const handleDecideProposal = async (winnerProposalId: string) => {
    setActionError(null);
    try {
      await decide({ winnerProposalId });
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось сохранить итог');
    }
  };

  const handleDirectDecide = async (e: FormEvent) => {
    e.preventDefault();
    setActionError(null);
    try {
      if (directTitle.trim()) {
        await decide({ directWinnerTitle: directTitle.trim() });
      } else if (selectedExistingWinnerId) {
        await decide({ winnerProposalId: selectedExistingWinnerId });
      } else {
        return;
      }
      setDirectTitle('');
      setSelectedExistingWinnerId('');
      setDirectModalOpen(false);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось сохранить итог');
    }
  };

  const handleReopenSelection = async () => {
    if (!window.confirm('Сбросить итог и открыть выбор заново?')) {
      return;
    }
    setActionError(null);
    try {
      await changeMode(EventStatus.COLLECTING, null);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Не удалось переоткрыть выбор');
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
            {(event.status === EventStatus.DECIDED ||
              (event.selection_mode && event.status === EventStatus.SELECTING)) && (
              <div className="flex items-center gap-2 flex-wrap">
                {event.status === EventStatus.DECIDED && (
                  <Badge tone={BadgeTone.SUCCESS}>
                    {EVENT_STATUS_LABELS[event.status]}
                  </Badge>
                )}
                {event.selection_mode && event.status === EventStatus.SELECTING && (
                  <Badge tone={BadgeTone.NEUTRAL}>
                    {SELECTION_MODE_LABELS[event.selection_mode]}
                  </Badge>
                )}
              </div>
            )}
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

      <div className="grid grid-cols-2 gap-1 rounded-xl bg-black/5 p-1" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === EventTab.TOPIC}
          onClick={() => setActiveTab(EventTab.TOPIC)}
          className={`rounded-lg py-2 text-sm font-medium transition cursor-pointer ${
            activeTab === EventTab.TOPIC
              ? 'bg-[var(--app-surface)] text-[var(--app-text)] shadow-sm'
              : 'text-[var(--app-hint)] hover:text-[var(--app-text)]'
          }`}
        >
          Тема
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === EventTab.TIME}
          onClick={() => setActiveTab(EventTab.TIME)}
          className={`rounded-lg py-2 text-sm font-medium transition cursor-pointer ${
            activeTab === EventTab.TIME
              ? 'bg-[var(--app-surface)] text-[var(--app-text)] shadow-sm'
              : 'text-[var(--app-hint)] hover:text-[var(--app-text)]'
          }`}
        >
          Время
        </button>
      </div>

      {actionError && (
        <Card className="border-[var(--app-danger)]">
          <Text className="text-[var(--app-danger)]">{actionError}</Text>
        </Card>
      )}

      {activeTab === EventTab.TIME ? (
        <TimeTab
          event={event}
          isAdmin={isAdmin}
          onUpdateConfig={updateTimeConfig}
          onAddAvailability={addTimeAvailability}
          onDeleteAvailability={deleteTimeAvailability}
          onChangeTimeMode={changeTimeMode}
          onVoteTime={castTimeVote}
          onScheduleTime={scheduleEventTime}
        />
      ) : (
        <>
          {(event.scheduled_at || event.description || isAdmin) && (
            <Card className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                {event.scheduled_at ? (
                  <button
                    type="button"
                    onClick={() => setActiveTab(EventTab.TIME)}
                    className="inline-flex items-center gap-2 text-sm cursor-pointer hover:text-[var(--app-accent)] transition"
                  >
                    <CalendarIcon size="sm" className="text-[var(--app-hint)]" />
                    <span>{formatLocalDateTime(event.scheduled_at)}</span>
                  </button>
                ) : (
                  <div />
                )}
                {isAdmin && (
                  <Button
                    variant={ButtonVariant.SECONDARY}
                    size={ButtonSize.SM}
                    onClick={openEditModal}
                  >
                    Редактировать
                  </Button>
                )}
              </div>
              {event.description && <Text variant={TextVariant.MUTED}>{event.description}</Text>}
            </Card>
          )}

      {event.status === EventStatus.DECIDED && event.winner_title && (
        <Card className="border-[var(--app-success)] bg-green-500/10 space-y-2">
          <div className="inline-flex items-center gap-2 text-[var(--app-success)] font-semibold">
            <TrophyIcon size="md" />
            <span>Итог</span>
          </div>
          <Text variant={TextVariant.TITLE}>{event.winner_title}</Text>
          {isAdmin && (
            <div className="flex flex-wrap gap-2 pt-1">
              <Button
                variant={ButtonVariant.SECONDARY}
                size={ButtonSize.SM}
                onClick={() => {
                  setDirectTitle('');
                  setSelectedExistingWinnerId(
                    event.winner_proposal_id ? String(event.winner_proposal_id) : '',
                  );
                  setDirectModalOpen(true);
                }}
              >
                Изменить итог
              </Button>
              <Button
                variant={ButtonVariant.SECONDARY}
                size={ButtonSize.SM}
                onClick={handleReopenSelection}
              >
                Переоткрыть выбор
              </Button>
            </div>
          )}
        </Card>
      )}

      {isAdmin && event.status !== EventStatus.DECIDED && (
        <Card className="space-y-3">
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Выбор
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
              Задать итог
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
              placeholder="Ваш вариант"
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
            <input
              type="text"
              maxLength={FieldLimit.PROPOSAL_COMMENT}
              value={proposalComment}
              onChange={(e) => setProposalComment(e.target.value)}
              placeholder="Комментарий"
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
                    <Text variant={TextVariant.CAPTION}>{proposal.author_name}</Text>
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
                  <Badge tone={BadgeTone.SUCCESS} iconOnly label="Голос учтён">
                    <CheckIcon size="sm" />
                  </Badge>
                )}
                {event.selection_mode === SelectionMode.PIKUCO && p.has_completed_pikuco && (
                  <Badge tone={BadgeTone.SUCCESS} iconOnly label="Готово">
                    <CheckIcon size="sm" />
                  </Badge>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>
        </>
      )}

      <Modal open={editOpen} title="Редактировать мероприятие" onClose={() => setEditOpen(false)}>
        <form onSubmit={handleSaveEdit} className="space-y-3">
          <div className="space-y-1">
            <label className="block text-sm font-medium">Название</label>
            <input
              type="text"
              required
              maxLength={FieldLimit.EVENT_TITLE}
              value={editTitle}
              onChange={(e) => setEditTitle(e.target.value)}
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-1">
            <label className="block text-sm font-medium">Описание</label>
            <textarea
              rows={2}
              maxLength={FieldLimit.EVENT_DESCRIPTION}
              value={editDescription}
              onChange={(e) => setEditDescription(e.target.value)}
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-1">
            <label className="block text-sm font-medium">Дата и время</label>
            <div className="flex gap-2">
              <input
                type="datetime-local"
                value={editScheduleInput}
                onChange={(e) => setEditScheduleInput(e.target.value)}
                className="flex-1 min-w-0 rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              />
              {(editScheduleInput || event.scheduled_at) && (
                <Button variant={ButtonVariant.DANGER} size={ButtonSize.SM} onClick={handleClearSchedule}>
                  Убрать дату
                </Button>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="block text-xs font-medium">Вариантов на участника</label>
              <input
                type="number"
                min={1}
                max={FieldLimit.MAX_PROPOSALS_PER_USER_CAP}
                value={editMaxPerUser}
                onChange={(e) => setEditMaxPerUser(Number(e.target.value))}
                className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium">Общий лимит вариантов</label>
              <input
                type="number"
                min={2}
                max={FieldLimit.MAX_TOTAL_PROPOSALS_CAP}
                value={editMaxTotal}
                onChange={(e) => setEditMaxTotal(Number(e.target.value))}
                className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <Button type="submit" fullWidth disabled={!editTitle.trim()}>
            Сохранить изменения
          </Button>
        </form>
      </Modal>

      <Modal
        open={directModalOpen}
        title={event.status === EventStatus.DECIDED ? 'Изменить итог' : 'Задать итог'}
        onClose={() => setDirectModalOpen(false)}
      >
        <form onSubmit={handleDirectDecide} className="space-y-3">
          <Text variant={TextVariant.MUTED}>
            {event.status === EventStatus.DECIDED
              ? 'Выберите другой вариант или введите свой.'
              : 'Выберите вариант из списка или введите свой.'}
          </Text>
          {event.proposals.length > 0 && (
            <div className="space-y-1">
              <label className="block text-sm font-medium">Из предложенных</label>
              <select
                value={selectedExistingWinnerId}
                onChange={(e) => {
                  setSelectedExistingWinnerId(e.target.value);
                  if (e.target.value) setDirectTitle('');
                }}
                className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
              >
                <option value="">Не выбрано</option>
                {event.proposals.map((p) => (
                  <option key={p.id} value={String(p.id)}>
                    {p.title}
                  </option>
                ))}
              </select>
            </div>
          )}
          <div className="space-y-1">
            <label className="block text-sm font-medium">Или свой вариант</label>
            <input
              type="text"
              maxLength={FieldLimit.PROPOSAL_TITLE}
              value={directTitle}
              onChange={(e) => {
                setDirectTitle(e.target.value);
                if (e.target.value.trim()) setSelectedExistingWinnerId('');
              }}
              placeholder="Название"
              className="w-full rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            />
          </div>
          <Button
            type="submit"
            fullWidth
            disabled={!directTitle.trim() && !selectedExistingWinnerId}
          >
            {event.status === EventStatus.DECIDED ? 'Сохранить' : 'Выбрать'}
          </Button>
        </form>
      </Modal>
    </div>
  );
}
