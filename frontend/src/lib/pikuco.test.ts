import { describe, expect, it } from 'vitest';
import { createBracket, getCurrentMatch, pickMatchWinner, type BracketOption } from './pikuco';

const deterministicRng = () => 0.5;

function makeOptions(count: number): BracketOption[] {
  return Array.from({ length: count }, (_, idx) => ({
    id: `option-${idx + 1}`,
    title: `Option ${idx + 1}`,
  }));
}

describe('pikuco bracket engine', () => {
  it('completes a 2-option bracket in a single match', () => {
    const options = makeOptions(2);
    let state = createBracket(options, deterministicRng);
    const match = getCurrentMatch(state);
    expect(match).not.toBeNull();
    expect(state.roundNumber).toBe(1);

    state = pickMatchWinner(state, match![0].id);
    expect(state.winner?.id).toBe(match![0].id);
    expect(state.scores[String(match![0].id)]).toBe(1);
    expect(state.scores[String(match![1].id)]).toBe(0);
    expect(getCurrentMatch(state)).toBeNull();
  });

  it('completes a 4-option bracket in 2 rounds (3 matches) and gives winner 2 wins', () => {
    const options = makeOptions(4);
    let state = createBracket(options, deterministicRng);
    let matchesPlayed = 0;

    while (!state.winner) {
      const match = getCurrentMatch(state);
      expect(match).not.toBeNull();
      state = pickMatchWinner(state, match![0].id);
      matchesPlayed += 1;
    }

    expect(matchesPlayed).toBe(3);
    expect(state.winner).not.toBeNull();
    expect(state.scores[String(state.winner!.id)]).toBe(2);
    const totalWins = Object.values(state.scores).reduce((sum, v) => sum + v, 0);
    expect(totalWins).toBe(3);
  });

  it('handles 5 options with odd-count byes without dropping or duplicating any option', () => {
    const options = makeOptions(5);
    let state = createBracket(options, deterministicRng);
    const seenIds = new Set<string>();
    let matchesPlayed = 0;

    while (!state.winner) {
      const match = getCurrentMatch(state);
      expect(match).not.toBeNull();
      const [left, right] = match!;
      expect(left.id).not.toBe(right.id);
      seenIds.add(left.id);
      seenIds.add(right.id);
      state = pickMatchWinner(state, left.id);
      matchesPlayed += 1;
    }

    // 5 options single elimination always takes exactly N - 1 = 4 matches
    expect(matchesPlayed).toBe(4);
    expect(seenIds.size).toBe(5);
    expect(Object.keys(state.scores)).toHaveLength(5);
    const totalWins = Object.values(state.scores).reduce((sum, v) => sum + v, 0);
    expect(totalWins).toBe(4);
  });
});
