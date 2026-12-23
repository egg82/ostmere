// What the mix page says of stores, goals and the day, from the payloads alone: what is now beside what the server says would be.
import type { Wire } from "../../api/reset";
import { items } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { idleOf, keyOf, refOf, WHOLE, type Part, type Ref } from "./shares";

type Preview = Wire["Preview"];
type Moving = { rate: number; fills_at: number | null; empties_at: number | null };

/** "4.2", never "0" for a share there is. */
export const percent = (bp: number): string => String(bp > 0 ? Math.max(0.1, Math.round(bp / 10) / 10) : 0);

const HOUR = 3600;
/** "+1.4", "−0.3" or "0": items an hour. */
export function hourly(rate: number): string {
  const n = items(rate * HOUR);
  return n === "0" ? n : `${rate < 0 ? "\u2212" : "+"}${n}`;
}

export interface StoreLine { id: string; name: string; now: string; after: string | null; way: "up" | "down" | "still"; until: string; changed: boolean }

function untilText(ctx: ScreenContext, s: Moving): string {
  const at = s.fills_at ?? s.empties_at;
  if (at === null) return s.rate === 0 ? ctx.word("steady") : "";
  if (at <= ctx.now()) return ctx.word(s.fills_at !== null ? "full" : "store_empty");
  return ctx.word(s.fills_at !== null ? "fills" : "empties", { d: span(at - ctx.now()) });
}

/** Every store, those that the edit changes first. */
export function storeLines(ctx: ScreenContext, view: View, after: Preview | null): StoreLine[] {
  const lines = view.stores.map((s): StoreLine => {
    const then = after?.stores_after.find((a) => a.store === s.store);
    const was: Moving = { rate: s.now.rate, fills_at: s.fills_at, empties_at: s.empties_at };
    const as = then ?? was;
    return {
      id: s.store, name: s.name, now: hourly(was.rate), after: then ? hourly(then.rate) : null, until: untilText(ctx, as),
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
      limited: store ? ctx.word("goal_limited", { store: store.name, n: items(held(store.now, ctx.now())) }) : limit?.name ?? "",
    };
  });
}

/** An amount that moves, as it is now. */
function held(m: Wire["Motion"], now: number): number {
  const moved = m.value + m.rate * (now - m.since);
  if (m.limit === null) return moved;
  return m.rate < 0 ? Math.max(m.limit, moved) : Math.min(m.limit, moved);
}

export interface DayLines { claimed: number; claims: Wire["Claim"][]; words: string[]; over: boolean }

/** What is spoken for before the player's own shares, and who is free. */
export function dayLines(ctx: ScreenContext, bar: Wire["DayBar"]): DayLines {
  const claimed = bar.claims.reduce((sum, c) => sum + c.share, 0);
  const fails = bar.claims.filter((c) => c.fails).map((c) => c.name);
  const over = claimed > WHOLE;
  return {
    claimed, claims: bar.claims, over,
    words: [
      ...(claimed > 0 ? [ctx.word("claims", { n: percent(claimed) })] : []),
      ...(over ? [ctx.word("over", { n: percent(claimed - WHOLE), what: fails.join(", ") })] : []),
      ...(bar.hands ? [`${ctx.word("free_people", { n: String(bar.hands.free) })} \u00b7 ${ctx.word("jobs_waiting", { n: String(bar.hands.jobs) })}`] : []),
    ],
  };
}

/** A part's name: a card's, another mix's, or that of the card that is gone. */
export function nameOf(view: View, mix: Wire["Mix"], r: Ref): string {
  if (r.kind === "mix") return view.mixes.find((m) => m.mix === r.id)?.name ?? "";
  return view.cards.find((c) => c.card === r.id)?.name ?? (mix.retired?.id === r.id ? mix.retired.name : "");
}

export interface Span { key: string; from: number; share: number; order: number }

/** Where each part lies on the bar, and the idle rest. */
export function spans(parts: readonly Part[]): { parts: Span[]; idle: number } {
  let from = 0;
  const out = parts.map((p, order) => {
    const s = { key: keyOf(refOf(p)), from, share: p.share, order };
    from += p.share;
    return s;
  });
  return { parts: out, idle: idleOf(parts) };
}
