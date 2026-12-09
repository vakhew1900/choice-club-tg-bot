import { useEffect, useMemo, useRef, useState } from 'react';
import type { EventDetailResponse, ProposalResponse } from '../../api/client';
import { WheelSubMode } from '../../constants/domain';
import { RefreshIcon, TrophyIcon, WheelIcon } from '../icons/Icons';
import { Badge, BadgeTone } from '../ui/Badge';
import { Button, ButtonSize, ButtonVariant } from '../ui/Button';
import { Card } from '../ui/Card';
import { Text, TextVariant } from '../ui/Text';

interface WheelOfFortuneProps {
  event: EventDetailResponse;
  isAdmin: boolean;
  onDecide: (winnerProposalId: string) => Promise<void>;
}

const SECTOR_COLORS = [
  '#2563eb',
  '#7c3aed',
  '#db2777',
  '#ea580c',
  '#059669',
  '#0891b2',
  '#4f46e5',
  '#ca8a04',
] as const;

const WHEEL_SIZE_PX = 280;
const SPIN_DURATION_MS = 3800;

function drawWheel(
  canvas: HTMLCanvasElement,
  items: readonly ProposalResponse[],
  rotationRad: number,
): void {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const dpr = typeof window !== 'undefined' ? window.devicePixelRatio || 1 : 1;
  canvas.width = WHEEL_SIZE_PX * dpr;
  canvas.height = WHEEL_SIZE_PX * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const cx = WHEEL_SIZE_PX / 2;
  const cy = WHEEL_SIZE_PX / 2;
  const radius = WHEEL_SIZE_PX / 2 - 14;

  ctx.clearRect(0, 0, WHEEL_SIZE_PX, WHEEL_SIZE_PX);

  if (items.length === 0) return;

  const sliceAngle = (Math.PI * 2) / items.length;

  items.forEach((item, index) => {
    const startAngle = rotationRad + index * sliceAngle;
    const endAngle = startAngle + sliceAngle;

    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, radius, startAngle, endAngle);
    ctx.closePath();
    ctx.fillStyle = SECTOR_COLORS[index % SECTOR_COLORS.length];
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = '#ffffff';
    ctx.stroke();

    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(startAngle + sliceAngle / 2);
    ctx.textAlign = 'right';
    ctx.fillStyle = '#ffffff';
    ctx.font = '600 12px -apple-system, BlinkMacSystemFont, sans-serif';
    const label = item.title.length > 16 ? `${item.title.slice(0, 15)}…` : item.title;
    ctx.fillText(label, radius - 12, 4);
    ctx.restore();
  });

  // Center cap
  ctx.beginPath();
  ctx.arc(cx, cy, 18, 0, Math.PI * 2);
  ctx.fillStyle = '#ffffff';
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = '#e5e7eb';
  ctx.stroke();

  // Top pointer triangle pointing down into the wheel (-PI/2)
  ctx.beginPath();
  ctx.moveTo(cx - 10, 4);
  ctx.lineTo(cx + 10, 4);
  ctx.lineTo(cx, 22);
  ctx.closePath();
  ctx.fillStyle = '#111827';
  ctx.fill();
}

function getSectorIndexAtTop(rotationRad: number, count: number): number {
  const sliceAngle = (Math.PI * 2) / count;
  const pointerAngle = -Math.PI / 2;
  const normalized =
    (((pointerAngle - rotationRad) % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
  return Math.floor(normalized / sliceAngle) % count;
}

export function WheelOfFortune({ event, isAdmin, onDecide }: WheelOfFortuneProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const animFrameRef = useRef<number | null>(null);

  const [subMode, setSubMode] = useState<WheelSubMode>(WheelSubMode.PICK);
  const [rotation, setRotation] = useState(0);
  const [spinning, setSpinning] = useState(false);
  const [eliminatedIds, setEliminatedIds] = useState<string[]>([]);
  const [pickedProposal, setPickedProposal] = useState<ProposalResponse | null>(null);
  const [deciding, setDeciding] = useState(false);

  const activeItems = useMemo(
    () => event.proposals.filter((p) => !eliminatedIds.includes(p.id)),
    [event.proposals, eliminatedIds],
  );

  const eliminatedItems = useMemo(
    () =>
      eliminatedIds
        .map((id) => event.proposals.find((p) => p.id === id))
        .filter((item): item is ProposalResponse => item !== undefined),
    [event.proposals, eliminatedIds],
  );

  const eliminationWinner =
    subMode === WheelSubMode.ELIMINATE && activeItems.length === 1 ? activeItems[0] : null;
  const candidateWinner = subMode === WheelSubMode.PICK ? pickedProposal : eliminationWinner;

  useEffect(() => {
    if (canvasRef.current) {
      drawWheel(canvasRef.current, activeItems, rotation);
    }
  }, [activeItems, rotation]);

  useEffect(() => {
    return () => {
      if (animFrameRef.current !== null) {
        cancelAnimationFrame(animFrameRef.current);
      }
    };
  }, []);

  const handleReset = () => {
    if (spinning) return;
    setEliminatedIds([]);
    setPickedProposal(null);
  };

  const handleSwitchSubMode = (nextMode: WheelSubMode) => {
    if (spinning) return;
    setSubMode(nextMode);
    setEliminatedIds([]);
    setPickedProposal(null);
  };

  const handleSpin = () => {
    if (!isAdmin || spinning || activeItems.length < 2) return;
    setSpinning(true);
    setPickedProposal(null);

    const startRotation = rotation;
    const extraSpins = (5 + Math.random() * 3) * Math.PI * 2;
    const targetRotation = startRotation + extraSpins;
    const startTime = performance.now();

    const step = (now: number) => {
      const elapsed = now - startTime;
      const t = Math.min(elapsed / SPIN_DURATION_MS, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      const currentRot = startRotation + (targetRotation - startRotation) * eased;
      setRotation(currentRot);

      if (t < 1) {
        animFrameRef.current = requestAnimationFrame(step);
      } else {
        setSpinning(false);
        const landedIdx = getSectorIndexAtTop(currentRot, activeItems.length);
        const landed = activeItems[landedIdx];
        if (landed) {
          if (subMode === WheelSubMode.PICK) {
            setPickedProposal(landed);
          } else {
            setEliminatedIds((prev) => [...prev, landed.id]);
          }
        }
      }
    };

    animFrameRef.current = requestAnimationFrame(step);
  };

  const handleFixWinner = async () => {
    if (!candidateWinner) return;
    setDeciding(true);
    try {
      await onDecide(candidateWinner.id);
    } finally {
      setDeciding(false);
    }
  };

  return (
    <Card className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <div className="inline-flex items-center gap-2">
          <WheelIcon size="md" className="text-[var(--app-accent)]" />
          <Text as="h2" variant={TextVariant.SUBTITLE}>
            Колесо фортуны
          </Text>
        </div>
        <Badge tone={BadgeTone.NEUTRAL}>
          {subMode === WheelSubMode.PICK ? 'На получение' : 'На выбывание'}
        </Badge>
      </div>

      {!isAdmin ? (
        <Text variant={TextVariant.MUTED}>
          Колесо фортуны крутит администратор комнаты. После фиксации победителя всем придёт
          уведомление в боте.
        </Text>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2">
            <Button
              size={ButtonSize.SM}
              variant={
                subMode === WheelSubMode.PICK ? ButtonVariant.PRIMARY : ButtonVariant.SECONDARY
              }
              disabled={spinning}
              onClick={() => handleSwitchSubMode(WheelSubMode.PICK)}
            >
              На получение
            </Button>
            <Button
              size={ButtonSize.SM}
              variant={
                subMode === WheelSubMode.ELIMINATE
                  ? ButtonVariant.PRIMARY
                  : ButtonVariant.SECONDARY
              }
              disabled={spinning}
              onClick={() => handleSwitchSubMode(WheelSubMode.ELIMINATE)}
            >
              На выбывание
            </Button>
          </div>

          <div className="flex justify-center">
            <canvas
              ref={canvasRef}
              style={{ width: `${WHEEL_SIZE_PX}px`, height: `${WHEEL_SIZE_PX}px` }}
            />
          </div>

          <div className="flex flex-wrap gap-2 justify-center">
            <Button disabled={spinning || activeItems.length < 2} onClick={handleSpin}>
              <WheelIcon size="sm" />
              {spinning ? 'Крутится...' : 'Крутить колесо'}
            </Button>
            {subMode === WheelSubMode.ELIMINATE && eliminatedItems.length > 0 && (
              <Button variant={ButtonVariant.SECONDARY} disabled={spinning} onClick={handleReset}>
                <RefreshIcon size="sm" />
                Сбросить
              </Button>
            )}
          </div>

          {candidateWinner && (
            <div className="rounded-xl border border-[var(--app-success)] bg-green-500/10 p-3 space-y-2">
              <Text variant={TextVariant.CAPTION}>Выпавший победитель:</Text>
              <Text variant={TextVariant.SUBTITLE}>{candidateWinner.title}</Text>
              <Button fullWidth disabled={deciding} onClick={handleFixWinner}>
                <TrophyIcon size="sm" />
                Зафиксировать победителя
              </Button>
            </div>
          )}

          {subMode === WheelSubMode.ELIMINATE && eliminatedItems.length > 0 && (
            <div className="pt-2 border-t border-[var(--app-border)] space-y-1.5">
              <Text variant={TextVariant.CAPTION}>Выбывшие ({eliminatedItems.length}):</Text>
              <div className="flex flex-wrap gap-1.5">
                {eliminatedItems.map((item, idx) => (
                  <Badge key={item.id} tone={BadgeTone.NEUTRAL}>
                    {idx + 1}. {item.title}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
