// What the mix page says of stores, goals and the day, from the payloads alone: what is now beside what the server says would be.
import type { Wire } from "../../api/reset";
import { rateWriter } from "../head/rates";
import { heldAt, itemsHeld } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { realStores } from "../shell/parts";
import { idleOf, keyOf, refOf, WHOLE, type Part, type Ref } from "./shares";

type Preview = Wire["Preview"];
type Moving = { rate: number; fills_at: number | null; empties_at: number | null; untimed?: boolean };

/** "4.2", never "0" for a share there is. */
export const percent = (bp: number): string => String(bp > 0 ? Math.max(0.1, Math.round(bp / 10) / 10) : 0);

export interface StoreLine { id: string; name: string; now: string; after: string | null; way: "up" | "down" | "still" | "uncounted"; until: string; changed: boolean }

/** When the store is full or out. What is so now is said first, while the rate doesn't take it away: a full one that isn't falling,
 * an empty one that nothing is coming to. A forecast looks only as far as `seen`: past that, the day is counted at the rate it starts with, as
 * the view counts it for now. Nothing is said where that count lands inside what was looked at, which found no such day. A store can be
 * full for a moment and still run out: the one that goes with its rate is said, but of a store that rises and is only forecast to run out, that. */
function untilText(ctx: ScreenContext, store: View["stores"][number], s: Moving, seen: number): string {
  const have = heldAt(store.now!, ctx.now());
  if (store.cap !== null && have >= store.cap && s.rate >= 0) return ctx.word("full");
  if (have <= 0 && (s.rate < 0 || s.rate === 0 && s.fills_at === null)) return ctx.word("store_empty");
  if (s.untimed) return "";
  const full = s.rate > 0 && (s.fills_at !== null || s.empties_at === null) || s.rate === 0 && (s.empties_at === null || s.fills_at !== null);
  let at = full ? s.fills_at : s.empties_at;
  if (at === null) {
    if (s.rate === 0) return ctx.word("steady");
    const end = full ? store.cap : 0;
    if (end === null) return "";
    at = ctx.now() + (end - have) / s.rate;
    if (at > ctx.now() && at <= seen) return "";
  }
  if (at <= ctx.now()) return ctx.word(full ? "full" : "store_empty");
  return ctx.word(full ? "fills" : "empties", { d: span(at - ctx.now()) });
}

/** Every store with a rate, those that the edit changes first. */
export function storeLines(ctx: ScreenContext, view: View, after: Preview | null): StoreLine[] {
  const lines = realStores(view).map((s): StoreLine => {
    if (!s.now) return { id: s.store, name: s.name, now: ctx.word("not_counted"), after: null, until: "", way: "uncounted", changed: false };
    const then = after?.stores_after.find((a) => a.store === s.store);
    const was: Moving = { rate: s.now.rate, fills_at: s.fills_at, empties_at: s.empties_at, untimed: s.untimed };
    const as = then ?? was, hourly = rateWriter(s, as.rate);
    return {
      id: s.store, name: s.name, now: hourly(was.rate), after: then ? hourly(then.rate) : null, until: untilText(ctx, s, as, then ? after!.until_at : ctx.now()),
      way: as.rate > 0 ? "up" : as.rate < 0 ? "down" : "still", changed: then !== undefined && then.rate !== was.rate,
    };
  });
  return [...lines.filter((l) => l.changed), ...lines.filter((l) => !l.changed)];
}

export interface GoalLine { card: string; name: string; now: string; after: string | null; limit: Wire["Thing"] | null; limited: string }

/** Each open goal: when it lands now and with the edit, and the store that limits it. */
export function goalLines(ctx: ScreenContext, view: View, after: Preview | null): GoalLine[] {
  const when = (l: Wire["Landing"]): string => (l.lands_at === null ? ctx.word("goal_never") : ctx.word("goal_in", { d: span(l.lands_at - ctx.now()) }));
  return view.landings.map((l) => {
    const then = after?.landings.find((a) => a.card === l.card);
    const limit = (then ?? l).short_of;
    const store = view.stores.find((s) => s.store === limit?.id);
    return {
      card: l.card, name: l.name, now: when(l), after: then ? when(then) : null, limit,
      limited: store?.now ? ctx.word("goal_limited", { store: store.name, n: itemsHeld(heldAt(store.now, ctx.now())) }) : limit?.name ?? "",
    };
  });
}

export interface SkillLine { skill: string; name: string; now: string; after: string }

/** Each skill's next level, when it comes as things stand and with the edit, those that the edit changes first. */
export function skillLines(ctx: ScreenContext, after: Preview | null): SkillLine[] {
  const when = (at: number | null): string => (at === null ? ctx.word("goal_never") : ctx.word("goal_in", { d: span(at - ctx.now()) }));
  const lines = (after?.skill_levels ?? []).map((s): SkillLine =>
    ({ skill: s.skill, name: `${s.name} ${ctx.word("level", { n: String(s.level) })}`, now: when(s.now_at), after: when(s.then_at) }));
  return [...lines.filter((l) => l.now !== l.after), ...lines.filter((l) => l.now === l.after)];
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
