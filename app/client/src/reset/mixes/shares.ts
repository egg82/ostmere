// The shares of one mix as the player sets them. Nothing here touches the page or knows what a share is worth.
import type { Wire } from "../../api/reset";
import { apportion } from "../../game/mixes/mix";

export type Part = Wire["SaveMix"]["parts"][number];
export type Ref = { kind: Part["kind"]; id: string };

/** The whole day, in basis points. */
export const WHOLE = 10_000;
/** One press of plus or minus: a whole percent. */
export const STEP = 100;

export const refOf = (p: Part): Ref => (p.kind === "card" ? { kind: "card", id: p.card } : { kind: "mix", id: p.mix });
export const keyOf = (r: Ref): string => `${r.kind}:${r.id}`;
const part = (r: Ref, share: number): Part => (r.kind === "card" ? { kind: "card", card: r.id, share } : { kind: "mix", mix: r.id, share });
const same = (p: Part, r: Ref): boolean => keyOf(refOf(p)) === keyOf(r);

export const shareOf = (parts: readonly Part[], r: Ref): number => parts.find((p) => same(p, r))?.share ?? 0;
export const idleOf = (parts: readonly Part[]): number => WHOLE - parts.reduce((sum, p) => sum + p.share, 0);

/** The share set, as far as there is idle time for it: no other share moves. One set to nothing keeps its place until it is saved. */
export function withShare(parts: readonly Part[], r: Ref, share: number): Part[] {
  const most = shareOf(parts, r) + Math.max(0, idleOf(parts));
  const set = part(r, Math.min(most, Math.max(0, Math.round(share))));
  return parts.some((p) => same(p, r)) ? parts.map((p) => (same(p, r) ? set : p)) : [...parts, set];
}

/** A card or mix joins with today's first share, an equal slice: out of the idle time, and what that lacks from the others in proportion. */
export function joined(parts: readonly Part[], r: Ref): Part[] {
  const others = kept(parts).filter((p) => !same(p, r)).sort((a, b) => b.share - a.share);   // largest first: it takes the rounding
  const mine = Math.floor(WHOLE / (others.length + 1));
  const gives = apportion(others.map((p) => p.share), Math.max(0, mine - Math.max(0, idleOf(parts))));
  const given = new Map(others.map((p, i) => [keyOf(refOf(p)), gives[i]!]));
  return [...parts.filter((p) => !same(p, r)).map((p) => ({ ...p, share: p.share - (given.get(keyOf(refOf(p))) ?? 0) })), part(r, mine)];
}

/** The next whole percent up or down, so that whole percents are reached from any share by the buttons alone. */
export const nudged = (share: number, way: 1 | -1): number => (way > 0 ? Math.floor(share / STEP) + 1 : Math.ceil(share / STEP) - 1) * STEP;

/** "4", "4.5" or "4,16" as basis points; null for anything else. */
export function typed(text: string): number | null {
  const m = /^\s*(\d{1,3}(?:[.,]\d{1,2})?)\s*%?\s*$/.exec(text);
  const bp = m ? Math.round(Number(m[1]!.replace(",", ".")) * STEP) : NaN;
  return bp <= WHOLE ? bp : null;
}

/** What is sent: a card with no share isn't in the mix. */
export const kept = (parts: readonly Part[]): Part[] => parts.filter((p) => p.share > 0);

/** The same cards with the same shares, whatever their order. */
export function alike(a: readonly Part[], b: readonly Part[]): boolean {
  const said = (parts: readonly Part[]): string => kept(parts).map((p) => `${keyOf(refOf(p))}=${p.share}`).sort().join();
  return said(a) === said(b);
}

/** Whether `mix` is `inside` or holds it at any depth: adding it there would go round in a ring. */
export function holds(mixes: readonly Wire["Mix"][], mix: string, inside: string, seen: readonly string[] = []): boolean {
  if (mix === inside) return true;
  if (seen.includes(mix)) return false;
  return (mixes.find((m) => m.mix === mix)?.parts ?? []).some((p) => p.kind === "mix" && holds(mixes, p.mix, inside, [...seen, mix]));
}
