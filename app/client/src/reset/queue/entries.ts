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

/** Under way with the whole day: it stays where it stands. */
export const stays = (row: Row): boolean => row.kind === "tap" && row.all_day;

/** The entry at `from` taken out and put back at `to`; the one at `fixed` (-1: none) stays, and the others move among themselves. */
function moved(entries: readonly Entry[], fixed: number, from: number, to: number): Entry[] {
  const next = entries.filter((_, i) => i !== fixed), among = (at: number): number => at - (fixed >= 0 && at > fixed ? 1 : 0);
  next.splice(among(to), 0, ...next.splice(among(from), 1));
  if (fixed >= 0) next.splice(fixed, 0, entries[fixed]!);
  return next;
}

export const placed = (rows: readonly Row[], from: number, to: number): SetQueue => setQueue(moved(rows.map(entryOf), rows.findIndex(stays), from, to));

/** A card's entry as `queue_as` says; a tap ends one stage past those done, under way or queued before it. */
export function withCard(view: View, card: Wire["Card"], underWay: boolean): SetQueue | null {
  if (card.queue_as === null) return null;
  const rows = view.queued.map(entryOf);
  if (card.queue_as === "run") return setQueue([...rows, { kind: "run", card: card.card }]);
  const before = rows.flatMap((r) => (r.kind === "tap" && r.card === card.card ? [r.until_stages] : []));
  return setQueue([...rows, { kind: "tap", card: card.card, until_stages: Math.max(card.stage - 1 + (underWay ? 1 : 0), ...before) + 1 }]);
}

/** The same entry before all others that can be moved: a start that came too late for the hands goes next. */
export function cardFirst(view: View, card: Wire["Card"], underWay: boolean): SetQueue | null {
  const { queue = [] } = withCard(view, card, underWay) ?? {}, fixed = view.queued.findIndex(stays);
  return queue.length > 0 ? setQueue(moved(queue, fixed, queue.length - 1, fixed === 0 ? 1 : 0)) : null;
}

export function goalWords(ctx: ScreenContext, goal: Goal): string {
  if (goal.kind === "store") return ctx.word("queue_store", { store: goal.name, n: itemsNeeded(goal.level_units) });
  if (goal.kind === "share") return ctx.word("queue_share", { store: goal.name, n: String(goal.share / 100) });
  return ctx.word("queue_skill", { skill: goal.name, n: String(goal.level) });
}

export const rowName = (ctx: ScreenContext, row: Row): string =>
  (row.kind === "mix" ? ctx.word("queue_until", { mix: row.name, goal: goalWords(ctx, row.until) }) : row.name);

/** What each entry is, with a count where the same one is in the queue twice. */
export function keysOf(rows: readonly Row[]): string[] {
  const seen = new Map<string, number>();
  return rows.map((r) => {
    const what = r.kind === "tap" ? `tap ${r.card} ${r.until_stages}` : r.kind === "run" ? `run ${r.card}` : `mix ${r.mix} ${JSON.stringify(r.until)}`;
    const n = (seen.get(what) ?? 0) + 1;
    seen.set(what, n);
    return `${what} ${n}`;
  });
}

/** The entry of this key taken out, or null when it is gone. */
export function withoutKey(rows: readonly Row[], key: string): SetQueue | null {
  const at = whereNow(rows, key);
  return at < 0 ? null : without(rows, at);
}

/** The entry of this key put where the entry of the key `to` is, or null when either is gone or they are one. */
export function movedKey(rows: readonly Row[], key: string, to: string): SetQueue | null {
  const from = whereNow(rows, key), at = whereNow(rows, to);
  return from < 0 || at < 0 || from === at || [from, at].includes(rows.findIndex(stays)) ? null : placed(rows, from, at);
}

/** The entry of this key one place up or down, past the one that stays, or null at an end. */
export function steppedKey(rows: readonly Row[], key: string, way: -1 | 1): SetQueue | null {
  const from = whereNow(rows, key), fixed = rows.findIndex(stays), beside = from + way;
  const to = beside === fixed ? beside + way : beside;
  return from < 0 || from === fixed || to < 0 || to >= rows.length ? null : placed(rows, from, to);
}

/** Where the entry of this key is now, or -1. Copies of one entry are the same thing, so the last one left stands in for another. */
function whereNow(rows: readonly Row[], key: string): number {
  const what = (k: string): string => k.slice(0, k.lastIndexOf(" "));
  const keys = keysOf(rows), at = keys.indexOf(key);
  return at >= 0 ? at : keys.reduce((last, k, i) => (what(k) === what(key) ? i : last), -1);
}
