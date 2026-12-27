// What the mix page reads of stores and the day, from the payloads alone.
import type { Wire } from "../../api/reset";
import { heldAt } from "../shell/amounts";
import { days, hoursOf, lasting, span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { waitLines } from "../shell/refusal";
import { worked } from "../work/facts";
import { el } from "../../ui/dom";
import { idleOf, keyOf, refOf, shareIn, wholes, WHOLE, type Part, type Ref } from "./shares";

type Moving = { rate: number; fills_at: number | null; empties_at: number | null; untimed?: boolean };

/** "4.2", never "0" for a share there is. */
export const percent = (bp: number): string => String(bp > 0 ? Math.max(0.1, Math.round(bp / 10) / 10) : 0);

/** A share as the drawing has it, in whole percents: a part too small for one still says that it is there. */
export const shared = (bp: number): string => (bp > 0 && bp < 50 ? percent(bp) : String(Math.round(bp / 100)));

const HOUR = 3600, DAY = 24 * HOUR;
/** An answer is a few seconds old when it is read, and its day isn't written as 23 hours for that. */
const SLACK = 60;

/** A time from now as it is written: of a store or a goal by `span`, a guess. `about`: it goes by the pace of the day that a forecast looked at, and is in whole days (SC40). */
export const saying = (ctx: ScreenContext, d: number, about: boolean, written = span): string => (about ? ctx.word("goal_about", { d: days(Math.max(1, Math.round(d / DAY))) }) : written(d));

/** "over" and how far a forecast looked: whole days, or whole hours under one. Null: not an hour. */
export function beyond(ctx: ScreenContext, seen: number): string | null {
  const reached = seen - ctx.now() + SLACK;
  if (reached < HOUR) return null;
  return ctx.word("goal_beyond", { d: reached < DAY ? hoursOf(Math.floor(reached / HOUR)) : days(Math.floor(reached / DAY)) });
}

/** When a goal or a skill's level lands on one side of an edit, as written. Past what its forecast looked at it is "about"; with none,
 * nothing of it moved, and it says how far the forecast looked (SC40). */
export function landsIn(ctx: ScreenContext, at: number | null, p: Pick<Wire["Preview"], "until_at">, written = lasting): string | null {
  return at === null ? beyond(ctx, p.until_at) : saying(ctx, at - ctx.now(), at > p.until_at, written);
}

/** It with its "in". "over …" stands by itself. */
export const inSaid = (ctx: ScreenContext, at: number | null, said: string): string => (at === null ? said : ctx.word("goal_in", { d: said }));

/** When the store is full or out, as a word and the time in its gap. What is so now is said first, while the rate doesn't take it away:
 * a full one that isn't falling, an empty one that nothing is coming to. `seen`: how far a forecast looked, null for the view's own
 * count. A forecast gives the time itself, past its look by that day's pace, and one it gives past the look is said even where the
 * starting rate goes the other way. With no time from it nothing of the store moved that way: `over` says how far it looked. The view
 * counts at its rate. A store can be full for a moment and still run out: the one that goes with its rate is said, but of a store that
 * rises and is only forecast to run out, that. A store taken in loads has its times counted for both sides (707): none is worked out from
 * its rate, and none goes by a look's pace. */
export interface Until { word: "" | "full" | "store_empty" | "steady" | "fills" | "empties"; d?: number; about?: boolean; over?: string }

export function until(ctx: ScreenContext, store: View["stores"][number], s: Moving, seen: number | null): Until {
  const have = heldAt(store.now!, ctx.now());
  if (store.cap !== null && have >= store.cap && s.rate >= 0) return { word: "full" };
  if (have <= 0 && (s.rate < 0 || s.rate === 0 && s.fills_at === null)) return { word: "store_empty" };
  if (s.untimed) return { word: "" };
  const full = s.rate > 0 && (s.fills_at !== null || s.empties_at === null) || s.rate === 0 && (s.empties_at === null || s.fills_at !== null)
    || seen !== null && s.fills_at !== null && s.fills_at > seen;
  let at = full ? s.fills_at : s.empties_at;
  if (at === null) {
    if (s.rate === 0) return { word: "steady" };
    if (store.carted !== 0) return { word: "" };
    const end = full ? store.cap : 0;
    if (end === null) return { word: "" };
    if (seen !== null) {
      const over = beyond(ctx, seen);
      return over === null ? { word: "" } : { word: "", over };
    }
    at = ctx.now() + (end - have) / s.rate;
    if (at <= ctx.now()) return { word: "" };
  }
  if (at <= ctx.now()) return { word: full ? "full" : "store_empty" };
  return { word: full ? "fills" : "empties", d: at - ctx.now(), about: store.carted === 0 && seen !== null && at > seen };
}

/** Why each job of a mix can't run, by its card: what the day says waits, else that its stores are full, as its tile does (907 b). */
export function rowWaits(ctx: ScreenContext, view: View, day: View["days"][number] | undefined): (card: string) => HTMLElement[] {
  const told = waitLines(ctx, day);
  return (id) => {
    const lines = told(id), card = view.cards.find((c) => c.card === id);
    if (lines.length > 0 || !card || worked(view, card)) return lines;
    return card.no_room ? [el("p", "why-not", ctx.word("store_full", { item: card.gives.map((g) => g.name).join(", ") }))] : [];
  };
}

/** Of each part of a mix, whether it is a job that can't run: finished, or its row says why. */
export function stalled(ctx: ScreenContext, view: View, day: View["days"][number] | undefined, parts: readonly Part[]): boolean[] {
  const why = rowWaits(ctx, view, day);
  const done = new Set(view.mixes.flatMap((m) => m.parts).flatMap((p) => (p.kind === "card" && p.finished ? [p.card] : [])));
  return parts.map((p) => p.kind === "card" && (done.has(p.card) || why(p.card).length > 0));
}

export interface DayLines { claimed: number; claims: Wire["Claim"][]; words: { text: string; over: boolean }[]; over: boolean }

/** What is spoken for before the player's own shares, and who is free. */
export function dayLines(ctx: ScreenContext, bar: Wire["DayBar"]): DayLines {
  const claimed = bar.claims.reduce((sum, c) => sum + c.share, 0);
  // the last to be filled is the first to fail
  const fails = bar.claims.filter((c) => c.fails).map((c) => c.name).filter((n) => n !== null).reverse();
  const over = claimed > WHOLE;
  return {
    claimed, claims: bar.claims, over,
    words: [
      ...(claimed > 0 ? [{ text: ctx.word("claims", { n: percent(claimed) }), over: over && fails.length === 0 }] : []),
      ...(over && fails.length > 0 ? [{ text: ctx.word("over", { n: percent(claimed - WHOLE), what: fails.join(", ") }), over: true }] : []),
      ...(bar.hands ? [{ text: `${ctx.word("free_people", { n: String(bar.hands.free) })} \u00b7 ${ctx.word("jobs_waiting", { n: String(bar.hands.jobs) })}`, over: false }] : []),
    ],
  };
}

/** Whether no mix of theirs is on, whatever runs: a crew has them (811), or the mix that runs gets none of the day (814). */
export const noMixOn = (day: View["days"][number]): boolean => day.crew_has !== null || day.mix_has === 0;

/** A part's name: a card's as the mix that has it says it, on screen or not, or another mix's. */
export function nameOf(view: View, mix: Wire["Mix"], r: Ref): string {
  if (r.kind === "mix") return view.mixes.find((m) => m.mix === r.id)?.name ?? "";
  const held = [mix, ...view.mixes].flatMap((m) => m.parts).find((p) => p.kind === "card" && p.card === r.id);
  return (held && "name" in held ? held.name : null) ?? view.cards.find((c) => c.card === r.id)?.name ?? "";
}

/** What of a mix nothing can take now: whether each of its parts is empty, and how much of the day is idle for it. `bar` is null where the
 * server hasn't said how this mix runs, and with nothing empty what is idle is what the mix leaves. */
export function idleIn(view: View, bar: Wire["DayBar"] | null, parts: readonly Part[]): { empty: boolean[]; idle: number; some: boolean } {
  const none = bar?.empty ?? [];
  const inside = (p: Part, seen: readonly string[]): boolean => {
    if (p.kind === "card") return none.includes(p.card);
    const held = seen.includes(p.mix) ? [] : view.mixes.find((m) => m.mix === p.mix)?.parts.filter((q) => q.share > 0) ?? [];
    return held.length > 0 && held.every((q) => inside(q, [...seen, p.mix]));
  };
  const some = bar !== null && none.length > 0;
  return { empty: parts.map((p) => inside(p, [])), idle: some ? bar.idle : idleOf(parts), some };
}

/** The idle time of `idleIn` in the percents of the rows: where it is the mix's own and that of its empty jobs, what those say. */
export function idlePercent(parts: readonly Part[], { empty, idle }: { empty: readonly boolean[]; idle: number }): number {
  const said = wholes(parts), of = (nums: readonly number[]): number => nums.filter((_, i) => empty[i]).reduce((a, b) => a + b, 0);
  return idle === idleOf(parts) + of(parts.map((p) => p.share)) ? said.idle + of(said.parts) : Math.round(idle / 100);
}

/** A card's share of a mix as its row says it. Null: it has no row there, or part of it comes through a mix inside. */
export function rowSaid(mixes: readonly Wire["Mix"][], mix: string | null, card: string): string | null {
  const parts = mixes.find((m) => m.mix === mix)?.parts ?? [], at = parts.findIndex((p) => p.kind === "card" && p.card === card);
  return at < 0 || parts[at]!.share !== shareIn(mixes, mix, card) ? null : String(wholes(parts).parts[at]);
}

/** No job in it, nor in a mix that it holds: the day it is on is idle (789, 802). */
export const emptied = (view: View, parts: readonly Part[]): boolean =>
  parts.every((p) => p.kind === "mix" && emptied(view, view.mixes.find((m) => m.mix === p.mix)?.parts ?? []));

export interface Span { key: string; from: number; share: number; order: number }

/** Where each part lies on the bar. */
export function spans(parts: readonly Part[]): Span[] {
  let from = 0;
  return parts.map((p, order) => {
    const s = { key: keyOf(refOf(p)), from, share: p.share, order };
    from += p.share;
    return s;
  });
}
