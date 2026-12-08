export interface BracketOption {
  readonly id: number;
  readonly title: string;
  readonly comment?: string | null;
  readonly authorName?: string;
}

export interface BracketState {
  readonly roundNumber: number;
  readonly pairs: readonly (readonly [BracketOption, BracketOption])[];
  readonly currentMatchIndex: number;
  readonly roundWinners: readonly BracketOption[];
  readonly scores: Readonly<Record<string, number>>;
  readonly winner: BracketOption | null;
}

function shuffle<T>(items: readonly T[], rng: () => number): T[] {
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i -= 1) {
    const j = Math.floor(rng() * (i + 1));
    const tmp = copy[i];
    copy[i] = copy[j];
    copy[j] = tmp;
  }
  return copy;
}

function buildRound(
  contestants: readonly BracketOption[],
  roundNumber: number,
  scores: Record<string, number>,
): BracketState {
  if (contestants.length === 1) {
    return {
      roundNumber,
      pairs: [],
      currentMatchIndex: 0,
      roundWinners: contestants,
      scores,
      winner: contestants[0],
    };
  }

  const pairs: [BracketOption, BracketOption][] = [];
  const roundWinners: BracketOption[] = [];

  for (let i = 0; i < contestants.length; i += 2) {
    if (i + 1 < contestants.length) {
      pairs.push([contestants[i], contestants[i + 1]]);
    } else {
      // Odd count: automatic bye to the next round
      roundWinners.push(contestants[i]);
    }
  }

  return {
    roundNumber,
    pairs,
    currentMatchIndex: 0,
    roundWinners,
    scores,
    winner: null,
  };
}

export function createBracket(
  options: readonly BracketOption[],
  rng: () => number = Math.random,
): BracketState {
  if (options.length < 2) {
    throw new Error('Pikuco bracket requires at least 2 options.');
  }
  const initialScores: Record<string, number> = {};
  for (const option of options) {
    initialScores[String(option.id)] = 0;
  }
  const shuffled = shuffle(options, rng);
  return buildRound(shuffled, 1, initialScores);
}

export function getCurrentMatch(
  state: BracketState,
): readonly [BracketOption, BracketOption] | null {
  if (state.winner !== null) {
    return null;
  }
  return state.pairs[state.currentMatchIndex] ?? null;
}

export function pickMatchWinner(
  state: BracketState,
  winnerId: number,
  rng: () => number = Math.random,
): BracketState {
  const match = getCurrentMatch(state);
  if (!match) {
    return state;
  }
  const chosen = match.find((opt) => opt.id === winnerId);
  if (!chosen) {
    throw new Error(`Option ${winnerId} is not part of the current match.`);
  }

  const nextScores: Record<string, number> = {
    ...state.scores,
    [String(chosen.id)]: (state.scores[String(chosen.id)] ?? 0) + 1,
  };
  const nextWinners = [...state.roundWinners, chosen];
  const nextIndex = state.currentMatchIndex + 1;

  if (nextIndex < state.pairs.length) {
    return {
      ...state,
      currentMatchIndex: nextIndex,
      roundWinners: nextWinners,
      scores: nextScores,
    };
  }

  if (nextWinners.length === 1) {
    return {
      roundNumber: state.roundNumber,
      pairs: [],
      currentMatchIndex: 0,
      roundWinners: nextWinners,
      scores: nextScores,
      winner: nextWinners[0],
    };
  }

  return buildRound(shuffle(nextWinners, rng), state.roundNumber + 1, nextScores);
}
