// The player's queue as it is sent back: whole, in its new order, without what only the page reads (names, how far a run is).
import type { Wire } from "../../api/reset";
import type { Action } from "../shell/actions";
import { itemsNeeded } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";

export type Row = View["queued"][number];
type SetQueue = Extract<Action, { kind: "set_queue" }>;
export type Entry = SetQueue["queue"][number];
type Until = Extract<Entry, { kind: "mix" }>["until"];
export type Goal = Extract<Row, { kind: "mix" }>["until"];

export function untilOf(goal: Goal): Until {
  if (goal.kind === "store") return { kind: "store", store: goal.store, level_units: goal.level_units };
  if (goal.kind === "share") return { kind: "share", store: goal.store, share: goal.share };
  return { kind: "skill", skill: goal.skill, level: goal.level };
}

export function entryOf(row: Row): Entry {
  if (row.kind === "tap") return { kind: "tap", card: row.card, until_stages: row.until_stages };
  if (row.kind === "run") return { kind: "run", card: row.card };
  return { kind: "mix", mix: row.mix, until: untilOf(row.until) };
}

export const setQueue = (rows: readonly Entry[], tapped = false): SetQueue => ({ kind: "set_queue", queue: [...rows], tapped });

export const without = (rows: readonly Row[], at: number): SetQueue => setQueue(rows.filter((_, i) => i !== at).map(entryOf));

/** The entry at `from` taken out and put back at `to`. */
export function placed(rows: readonly Row[], from: number, to: number): SetQueue {
  const next = rows.map(entryOf);
  next.splice(to, 0, ...next.splice(from, 1));
  return setQueue(next);
}

/** A card's entry as `queue_as` says; a tap ends one stage past those done, under way or queued before it. */
export function withCard(view: View, card: Wire["Card"], underWay: boolean): SetQueue | null {
  if (card.queue_as === null) return null;
  const rows = view.queued.map(entryOf);
  if (card.queue_as === "run") return setQueue([...rows, { kind: "run", card: card.card }]);
  const before = rows.flatMap((r) => (r.kind === "tap" && r.card === card.card ? [r.until_stages] : []));
  return setQueue([...rows, { kind: "tap", card: card.card, until_stages: Math.max(card.stage - 1 + (underWay ? 1 : 0), ...before) + 1 }]);
}

/** The same entry before all others: a start that came too late for the hands goes next. */
export function cardFirst(view: View, card: Wire["Card"], underWay: boolean): SetQueue | null {
  const { queue = [] } = withCard(view, card, underWay) ?? {};
  return queue.length > 0 ? setQueue([...queue.slice(-1), ...queue.slice(0, -1)]) : null;
}

export function goalWords(ctx: ScreenContext, goal: Goal): string {
  if (goal.kind === "store") return ctx.word("queue_store", { store: goal.name, n: itemsNeeded(goal.level_units) });
  if (goal.kind === "share") return ctx.word("queue_share", { store: goal.name, n: String(goal.share / 100) });
  return ctx.word("queue_skill", { skill: goal.name, n: String(goal.level) });
}

export const rowName = (ctx: ScreenContext, row: Row): string =>
  (row.kind === "mix" ? ctx.word("queue_until", { mix: row.name, goal: goalWords(ctx, row.until) }) : row.name);
