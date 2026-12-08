import { useMemo, useState } from 'react';
import type { EventDetailResponse } from '../../api/client';
import { CheckIcon, TrophyIcon, VoteIcon } from '../icons/Icons';
import { Badge, BadgeTone } from '../ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../ui/Button';
import { Card } from '../ui/Card';
import { Text, TextVariant } from '../ui/Text';

interface VotingPanelProps {
  event: EventDetailResponse;
  isAdmin: boolean;
  onVote: (proposalId: number) => Promise<void>;
  onDecide: (winnerProposalId: number) => Promise<void>;
}

export function VotingPanel({ event, isAdmin, onVote, onDecide }: VotingPanelProps) {
  const [busyId, setBusyId] = useState<number | null>(null);
  const [selectedWinnerId, setSelectedWinnerId] = useState<number | null>(null);
  const [deciding, setDeciding] = useState(false);

  const totalVotes = useMemo(
    () => event.proposals.reduce((sum, p) => sum + p.vote_count, 0),
    [event.proposals],
  );

  const leaderId = useMemo(() => {
    if (event.proposals.length === 0) return null;
    const sorted = [...event.proposals].sort((a, b) => b.vote_count - a.vote_count);
    return sorted[0].id;
  }, [event.proposals]);

  const effectiveWinnerId = selectedWinnerId ?? leaderId;

  const handleVote = async (proposalId: number) => {
    setBusyId(proposalId);
    try {
      await onVote(proposalId);
    } finally {
      setBusyId(null);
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
    <Card className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div className="inline-flex items-center gap-2">
          <VoteIcon size="md" className="text-[var(--app-accent)]" />
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Голосование
          </Text>
        </div>
        <Text variant={TextVariant.CAPTION}>Всего голосов: {totalVotes}</Text>
      </div>

      <div className="space-y-2">
        {event.proposals.map((proposal) => {
          const isMyVote = event.my_vote_proposal_id === proposal.id;
          const pct = totalVotes > 0 ? Math.round((proposal.vote_count / totalVotes) * 100) : 0;

          return (
            <button
              key={proposal.id}
              type="button"
              disabled={busyId !== null}
              onClick={() => handleVote(proposal.id)}
              className={`w-full text-left rounded-xl border p-3 transition cursor-pointer ${
                isMyVote
                  ? 'border-[var(--app-accent)] bg-[var(--app-accent)]/10'
                  : 'border-[var(--app-border)] bg-[var(--app-bg)] hover:border-[var(--app-accent)]/50'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <Text className="font-medium break-words">{proposal.title}</Text>
                  {proposal.comment && (
                    <Text variant={TextVariant.CAPTION} className="break-words">
                      {proposal.comment}
                    </Text>
                  )}
                  <Text variant={TextVariant.CAPTION}>Автор: {proposal.author_name}</Text>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  {isMyVote && (
                    <Badge tone={BadgeTone.ACCENT}>
                      <CheckIcon size="sm" />
                      Ваш голос
                    </Badge>
                  )}
                  <Badge tone={BadgeTone.NEUTRAL}>
                    {proposal.vote_count} ({pct}%)
                  </Badge>
                </div>
              </div>
              <div className="mt-2 h-1.5 w-full rounded-full bg-black/10 overflow-hidden">
                <div
                  className="h-full rounded-full bg-[var(--app-accent)] transition-all"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </button>
          );
        })}
      </div>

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
                  {p.title} ({p.vote_count})
                </option>
              ))}
            </select>
            <Button
              variant={ButtonVariant.PRIMARY}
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
