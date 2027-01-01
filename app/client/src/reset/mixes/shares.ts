// The shares of one mix as the player sets them. Nothing here touches the page or knows what a share is worth.
import type { View } from "../shell/screen";
import type { Wire } from "../../api/reset";
import { apportion, percents } from "../../game/mixes/mix";
import { jobsOf, summed } from "./inside";

export type Part = Wire["SaveMix"]["parts"][number];
export type Ref = { kind: Part["kind"]; id: string };

/** The whole day, in basis points. */
export const WHOLE = 10_000;
/** One press of plus or minus. */
export const STEP = 500;
export const PERCENT = 100;
/** Less idle time than this is none: what three thirds leave over. */
export const HALF = 50;

export const refOf = (p: Part): Ref => (p.kind === "card" ? { kind: "card", id: p.card } : { kind: "mix", id: p.mix });
export const keyOf = (r: Ref): string => `${r.kind}:${r.id}`;
const part = (r: Ref, share: number): Part => (r.kind === "card" ? { kind: "card", card: r.id, share, name: null, finished: false } : { kind: "mix", mix: r.id, share });
const same = (p: Part, r: Ref): boolean => keyOf(refOf(p)) === keyOf(r);

export const shareOf = (parts: readonly Part[], r: Ref): number => parts.find((p) => same(p, r))?.share ?? 0;
export const idleOf = (parts: readonly Part[]): number => WHOLE - parts.reduce((sum, p) => sum + p.share, 0);

/** What a mix's parts and its idle time are said to be, in whole percents that come to 100 (827). What is saved stays as it is. */
export function wholes(parts: readonly { share: number }[]): { parts: number[]; idle: number } {
  const left = WHOLE - parts.reduce((sum, p) => sum + p.share, 0);
  const out = percents([...parts.map((p) => p.share), ...(left < HALF ? [] : [left])]);
  return { parts: out.slice(0, parts.length), idle: out[parts.length] ?? 0 };
}

/** A card's share of a mix, inside other mixes too. `way`: the mixes that one is inside, which add nothing in it. */
export const shareIn = (mixes: readonly Wire["Mix"][], mix: string | null, card: string, way: readonly string[] = []): number => mix === null ? 0
  : summed(mixes, 0, (parts, of) => parts.reduce((sum, p) => sum + (p.kind === "card" ? (p.card === card ? p.share : 0) : (p.share * of(p.mix)) / WHOLE), 0))(mix, way);

/** What each of these gives of `lacks`. The largest gives until it is level with the next, then those two give alike, and so on down: so no
 * run of presses goes back and forth between two of about a size. What doesn't divide falls to the first of them. */
function given(shares: readonly number[], lacks: number): number[] {
  const left = [...shares];
  while (lacks > 0) {
    const top = Math.max(...left);
    if (!(top > 0)) break;
    const next = Math.max(0, ...left.filter((s) => s < top));
    const level = left.flatMap((s, i) => (s === top ? [i] : []));
    const gives = Math.min(lacks, (top - next) * level.length);
    level.forEach((i, n) => { left[i] = top - Math.floor(gives / level.length) - (n < gives % level.length ? 1 : 0); });
    lacks -= gives;
  }
  return shares.map((s, i) => s - left[i]!);
}

/** The share set. More comes out of the idle time, and what that lacks from the largest of the others; less goes to the idle time. One set
 * to nothing keeps its place until it is saved. */
export function withShare(parts: readonly Part[], r: Ref, share: number): Part[] {
  const all = parts.some((p) => same(p, r)) ? parts : [...parts, part(r, 0)];
  const set = Math.min(WHOLE, Math.max(0, Math.round(share)));
  const gives = given(all.map((p) => (same(p, r) ? 0 : p.share)), set - shareOf(parts, r) - Math.max(0, idleOf(parts)));
  return all.map((p, i) => ({ ...p, share: same(p, r) ? set : p.share - gives[i]! }));
}

/** Without this one: its share is idle time. */
export const takenOut = (parts: readonly Part[], r: Ref): Part[] => parts.filter((p) => !same(p, r));

/** One press of plus or minus: to the next whole step first, then by steps. */
export function nudged(parts: readonly Part[], r: Ref, way: 1 | -1): Part[] {
  const at = shareOf(parts, r) / STEP;
  return withShare(parts, r, (way > 0 ? Math.floor(at) + 1 : Math.ceil(at) - 1) * STEP);
}

/** How long a held press waits before it goes on for the nth time, in milliseconds. */
export const heldWait = (n: number): number => (n === 0 ? 450 : n < 8 ? 160 : 70);

/** The whole of it shared out alike, but for those of `out`, which get none. What doesn't divide falls to the first of them. With none
 * to share it, nothing moves. */
export function evenly(parts: readonly Part[], out: readonly Ref[]): Part[] {
  const sharing = parts.filter((p) => !out.some((r) => same(p, r))).map((p) => keyOf(refOf(p)));
  if (sharing.length === 0) return [...parts];
  const each = Math.floor(WHOLE / sharing.length);
  return parts.map((p) => {
    const at = sharing.indexOf(keyOf(refOf(p)));
    return { ...p, share: at < 0 ? 0 : each + (at < WHOLE % sharing.length ? 1 : 0) };
  });
}

/** The border after the i-th dragged to this place on the bar: what it moves goes between the two at it, or for the last to and from idle time. */
export function dragged(parts: readonly Part[], i: number, to: number): Part[] {
  if (i < 0) return [...parts];   // no job that counts stands before this border
  const from = parts.slice(0, i).reduce((sum, p) => sum + p.share, 0);
  const next = parts[i + 1];
  const both = parts[i]!.share + (next ? next.share : idleOf(parts));
  const mine = Math.min(both, Math.max(0, Math.round(to) - from));
  return parts.map((p, n) => (n === i ? { ...p, share: mine } : n === i + 1 ? { ...p, share: both - mine } : p));
}

/** The job whose place another takes stands aside once that one has a row: its share is no part of the 100% (903). Null: none does. */
export function asideOf(parts: readonly Part[], retired: View["mixes"][number]["retired"]): Ref | null {
  if (!retired) return null;
  const old: Ref = { kind: "card", id: retired.id }, has = (r: Ref): boolean => parts.some((p) => same(p, r));
  return has(old) && has({ kind: "card", id: retired.heir.id }) ? old : null;
}

/** `how` on the parts that make up the 100%. The one aside keeps its place and share, and an edit `of` that one is of it alone. */
export function past(parts: readonly Part[], aside: Ref | null, how: (rest: readonly Part[]) => Part[], of?: Ref): Part[] {
  const at = aside ? parts.findIndex((p) => same(p, aside)) : -1;
  if (at < 0) return how(parts);
  const alone = of !== undefined && keyOf(of) === keyOf(aside!);
  const rest = parts.filter((_, i) => i !== at), out = how(alone ? [parts[at]!] : rest);
  return alone ? parts.map((p, i) => (i === at ? out[0]! : p)) : [...out.slice(0, at), parts[at]!, ...out.slice(at)];
}

/** The parts as the percents and the bar count them: the one aside at nothing, in its place. */
export const counted = (parts: readonly Part[], aside: Ref | null): Part[] =>
  parts.map((p) => (aside && same(p, aside) ? { ...p, share: 0 } : p));

/** A card or mix joins with today's first share, an equal slice: out of the idle time, and what that lacks from the others in proportion. */
export function joined(parts: readonly Part[], r: Ref): Part[] {
  const others = kept(parts).filter((p) => !same(p, r)).sort((a, b) => b.share - a.share);   // largest first: it takes the rounding
  const mine = Math.floor(WHOLE / (others.length + 1));
  const gives = apportion(others.map((p) => p.share), Math.max(0, mine - Math.max(0, idleOf(parts))));
  const given = new Map(others.map((p, i) => [keyOf(refOf(p)), gives[i]!]));
  return [...parts.filter((p) => !same(p, r)).map((p) => ({ ...p, share: p.share - (given.get(keyOf(refOf(p))) ?? 0) })), part(r, mine)];
}

/** "4", "4.5" or "4,16" as basis points; null for anything else. */
export function typed(text: string): number | null {
  const m = /^\s*(\d{1,3}(?:[.,]\d{1,2})?)\s*%?\s*$/.exec(text);
  const bp = m ? Math.round(Number(m[1]!.replace(",", ".")) * PERCENT) : NaN;
  return bp <= WHOLE ? bp : null;
}

/** What is sent: a card with no share isn't in the mix. */
export const kept = (parts: readonly Part[]): Part[] => parts.filter((p) => p.share > 0).map((p) => part(refOf(p), p.share));

/** The part `key` in the place of the part `to`: a mix's order says which build is paid first. */
export function movedPart(parts: readonly Part[], key: string, to: string): Part[] {
  const next = [...parts], from = next.findIndex((p) => keyOf(refOf(p)) === key), at = next.findIndex((p) => keyOf(refOf(p)) === to);
  if (from >= 0 && at >= 0) next.splice(at, 0, ...next.splice(from, 1));
  return next;
}

/** The same cards with the same shares, in the same order. */
export function alike(a: readonly Part[], b: readonly Part[]): boolean {
  const said = (parts: readonly Part[]): string => kept(parts).map((p) => `${keyOf(refOf(p))}=${p.share}`).join();
  return said(a) === said(b);
}

/** Whether `mix` is `inside` or holds it at any depth: adding it there would go round in a ring. */
export function holds(mixes: readonly Wire["Mix"][], mix: string, inside: string): boolean {
  const seen = new Set<string>();
  jobsOf(mixes, mix, seen);
  return seen.has(inside);
}

/** The jobs in the mix, straight or through another, for which the server refuses it on this row. An older build that answers while a
 * deploy rolls names none. */
export const keptOut = (view: Pick<Wire["View"], "mixes">, day: Wire["Day"], mix: string): ReturnType<typeof jobsOf> =>
  jobsOf(view.mixes, mix).filter((p) => (day.kept_out ?? []).includes(p.card));

export const mayRun = (view: Pick<Wire["View"], "mixes">, day: Wire["Day"], mix: string): boolean => keptOut(view, day, mix).length === 0;

/** Of a job that may be in no saved mix yet. */
export const anothers = (view: Pick<Wire["View"], "cards">, day: Wire["Day"], card: string): boolean =>
  view.cards.some((c) => c.card === card && (c.crews_job || !!c.theirs)) && !day.may_add.includes(card);

/** Whether a list of mixes offers this one to the row. One with nothing in it is only the day it was saved for (790). */
export const offers = (view: Pick<Wire["View"], "mixes">, day: Wire["Day"], mix: Wire["Mix"]): boolean =>
  mix.parts.some((p) => p.share > 0) && mayRun(view, day, mix.mix);

/** Whether the row's list has the mix: one that it offers, or one kept out by jobs that are on no page now, which the list names. */
export const listed = (view: Pick<Wire["View"], "cards" | "mixes">, day: Wire["Day"], mix: Wire["Mix"]): boolean =>
  offers(view, day, mix) || mix.parts.some((p) => p.share > 0) && keptOut(view, day, mix.mix).every((p) => !view.cards.some((c) => c.card === p.card));

/** A person in town, whose work is the town's while no mix is on their day (SC41). */
export const ofTown = (view: Pick<View, "days">, day: View["days"][number]): boolean => day.kind === "person" && day.owner !== view.days[0]?.owner;

/** The days that a page has a row or a name to pick for: the player's, then the town mixes, then the others. The first town mix is
 * among them only while somebody is on it. */
export function listedDays(view: Pick<View, "days">): View["days"] {
  const [own, ...others] = view.days, first = view.days.find((d) => d.kind === "town_mix");
  const towns = others.filter((d) => d.kind === "town_mix" && (d !== first || d.person_ids.length > 0));
  return own ? [own, ...towns, ...others.filter((d) => d.kind !== "town_mix")] : [];
}

/** The town mix that this person is on. */
export function townMixOf(view: Pick<View, "days" | "people">, day: View["days"][number]): View["days"][number] | undefined {
  const group = view.people.find((p) => p.person === (day.person ?? day.owner))?.in_group;
  return group?.kind === "town_mix" ? view.days.find((d) => d.owner === group.owner) : undefined;
}

/** The lines of a day with no mix of its own, which a mix begun on it starts with: saving one added job takes nobody off them (818). */
export function linesOf(view: Pick<View, "cards" | "days">, day: View["days"][number]): Part[] {
  if (day.owner === view.days[0]?.owner || day.active !== null || day.running !== null) return [];
  // a job that ends has stages, and stays a line beside the mix, as a line does that is their crew's and not theirs
  return day.job_parts.filter((line) => !anothers(view, day, line.card) && view.cards.some((c) => c.card === line.card && c.mixable && c.stages.length === 0))
    .map((line) => part({ kind: "card", id: line.card }, line.share));
}
