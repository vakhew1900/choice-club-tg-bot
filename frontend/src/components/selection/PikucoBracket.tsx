import { useMemo, useState } from 'react';
import type { EventDetailResponse } from '../../api/client';
import {
  type BracketOption,
  type BracketState,
  createBracket,
  getCurrentMatch,
  pickMatchWinner,
} from '../../lib/pikuco';
import { CheckIcon, RefreshIcon, SwordsIcon, TrophyIcon } from '../icons/Icons';
import { Badge, BadgeTone } from '../ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../ui/Button';
import { Card } from '../ui/Card';
import { Text, TextVariant } from '../ui/Text';

interface PikucoBracketProps {
  event: EventDetailResponse;
  isAdmin: boolean;
  onSubmitResult: (winnerProposalId: number, scores: Record<string, number>) => Promise<void>;
  onDecide: (winnerProposalId: number) => Promise<void>;
}

export function PikucoBracket({
  event,
  isAdmin,
  onSubmitResult,
  onDecide,
}: PikucoBracketProps) {
  const options: BracketOption[] = useMemo(
    () =>
      event.proposals.map((p) => ({
        id: p.id,
        title: p.title,
        comment: p.comment,
        authorName: p.author_name,
      })),
    [event.proposals],
  );

  const [bracket, setBracket] = useState<BracketState | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submittedLocal, setSubmittedLocal] = useState(false);
  const [selectedWinnerId, setSelectedWinnerId] = useState<number | null>(null);
  const [deciding, setDeciding] = useState(false);

  const currentMatch = bracket ? getCurrentMatch(bracket) : null;

  const leaderId =
    event.pikuco_leaderboard.length > 0
      ? event.pikuco_leaderboard[0].proposal_id
      : event.proposals[0]?.id ?? null;
  const effectiveWinnerId = selectedWinnerId ?? leaderId;

  const handleStart = () => {
    setSubmittedLocal(false);
    setBracket(createBracket(options));
  };

  const handlePick = (winnerId: number) => {
    setBracket((prev) => (prev ? pickMatchWinner(prev, winnerId) : prev));
  };

  const handleSubmit = async () => {
    if (!bracket?.winner) return;
    setSubmitting(true);
    try {
      await onSubmitResult(bracket.winner.id, { ...bracket.scores });
      setSubmittedLocal(true);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDecide = async () => {
    if (effectiveWinnerId === null) return;
    setDeciding(true);
    try {
      await onDecide(effectiveWinnerId);
    } finally {
      setDeciding(false);
    }
  };

  return (
    <Card className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <div className="inline-flex items-center gap-2">
          <SwordsIcon size="md" className="text-[var(--app-accent)]" />
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Турнир Pikuco
          </Text>
        </div>
        {event.my_pikuco_submitted && (
          <Badge tone={BadgeTone.SUCCESS}>
            <CheckIcon size="sm" />
            Результат отправлен
          </Badge>
        )}
      </div>

      {!bracket ? (
        <div className="space-y-3">
          <Text variant={TextVariant.MUTED}>
            Пройдите классическую турнирную сетку локально, затем отправьте итоговый результат на
            сервер одним нажатием.
          </Text>
          <Button fullWidth onClick={handleStart}>
            <SwordsIcon size="sm" />
            {event.my_pikuco_submitted ? 'Пройти сетку заново' : 'Начать турнир'}
          </Button>
        </div>
      ) : currentMatch ? (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <Badge tone={BadgeTone.ACCENT}>Раунд {bracket.roundNumber}</Badge>
            <Text variant={TextVariant.CAPTION}>
              Пара {bracket.currentMatchIndex + 1} из {bracket.pairs.length}
            </Text>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {currentMatch.map((option) => (
              <button
                key={option.id}
                type="button"
                onClick={() => handlePick(option.id)}
                className="rounded-2xl border-2 border-[var(--app-border)] bg-[var(--app-bg)] p-4 text-left hover:border-[var(--app-accent)] transition cursor-pointer space-y-1"
              >
                <Text variant={TextVariant.SUBTITLE} className="break-words">
                  {option.title}
                </Text>
                {option.comment && (
                  <Text variant={TextVariant.MUTED} className="break-words">
                    {option.comment}
                  </Text>
                )}
                {option.authorName && (
                  <Text variant={TextVariant.CAPTION}>Автор: {option.authorName}</Text>
                )}
              </button>
            ))}
          </div>
        </div>
      ) : (
        bracket.winner && (
          <div className="space-y-3 rounded-xl bg-[var(--app-bg)] p-4 border border-[var(--app-border)]">
            <div className="inline-flex items-center gap-2 text-[var(--app-success)] font-semibold">
              <TrophyIcon size="md" />
              <span>Ваш победитель сетки</span>
            </div>
            <Text variant={TextVariant.TITLE}>{bracket.winner.title}</Text>
            <div className="flex flex-wrap gap-2">
              <Button disabled={submitting} onClick={handleSubmit}>
                <CheckIcon size="sm" />
                {submittedLocal ? 'Обновить результат' : 'Отправить результат'}
              </Button>
              <Button variant={ButtonVariant.SECONDARY} onClick={handleStart}>
                <RefreshIcon size="sm" />
                Переиграть
              </Button>
            </div>
          </div>
        )
      )}

      {event.pikuco_leaderboard.length > 0 && (
        <div className="pt-3 border-t border-[var(--app-border)] space-y-2">
          <Text as="h3" variant={TextVariant.SUBTITLE}>
            Общий рейтинг участников
          </Text>
          <div className="space-y-1.5">
            {event.pikuco_leaderboard.map((entry, idx) => (
              <div
                key={entry.proposal_id}
                className="rounded-xl bg-[var(--app-bg)] px-3 py-2 flex items-center justify-between gap-2"
              >
                <Text className="font-medium truncate">
                  {idx + 1}. {entry.title}
                </Text>
                <Text variant={TextVariant.CAPTION} className="shrink-0">
                  Побед: {entry.total_wins} · 1-х мест: {entry.first_places}
                </Text>
              </div>
            ))}
          </div>
        </div>
      )}

      {isAdmin && event.proposals.length > 0 && (
        <div className="pt-3 border-t border-[var(--app-border)] space-y-2">
          <Text variant={TextVariant.CAPTION}>Зафиксировать победителя:</Text>
          <div className="flex flex-wrap gap-2">
            <select
              value={effectiveWinnerId ?? ''}
              onChange={(e) => setSelectedWinnerId(Number(e.target.value))}
              className="flex-1 min-w-0 rounded-xl border border-[var(--app-border)] bg-[var(--app-bg)] px-3 py-2 text-sm"
            >
              {event.proposals.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
            <Button
              size={ButtonSize.SM}
              disabled={deciding || effectiveWinnerId === null}
              onClick={handleDecide}
            >
              <TrophyIcon size="sm" />
              Зафиксировать
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}
