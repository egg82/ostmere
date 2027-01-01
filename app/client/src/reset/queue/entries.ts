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

/** Null for the hours that an answer costs: the server keeps that row where it is. */
export function entryOf(row: Row): Entry | null {
  if (row.kind === "hours") return null;
  if (row.kind === "tap") return { kind: "tap", card: row.card, times: row.times, before_rules: row.before_rules };
  if (row.kind === "run") return { kind: "run", card: row.card, times: row.times, before_rules: row.before_rules };
  return { kind: "mix", mix: row.mix, until: untilOf(row.until) };
}

export const setQueue = (rows: readonly (Entry | null)[], tapped = false): SetQueue => ({ kind: "set_queue", queue: rows.filter((r) => r !== null), tapped });

export const without = (rows: readonly Row[], at: number): SetQueue => setQueue(rows.filter((_, i) => i !== at).map(entryOf));

/** Under way with the whole day: it is only read. */
export const stays = (row: Row): boolean => row.kind === "tap" && row.all_day;

/** What an answer picked: it can't be moved or taken out. */
const picked = (row: Row): boolean => row.kind === "hours" || row.kind === "tap" && row.answered;

/** How many of the row's jobs wait: all of them but the one under way. */
export const waiting = (row: Row, on: boolean): number => (row.kind === "mix" ? 1 : (row.kind === "hours" ? 1 : row.times) - (on ? 1 : 0));

/** What waits in Next, of one card or of all, without what is under way (SC23): the number on a tile, in the strip and on Next's row. */
export const waitingIn = (view: View, card?: string): number => view.queued.reduce((sum, row, at) => {
  if (card !== undefined && (row.kind === "mix" || row.kind === "hours" || row.card !== card)) return sum;
  return sum + (row.kind === "mix" && view.queued_on === at ? 0 : waiting(row, view.queued_on === at));
}, 0);

/** The place of the rule that has the hands, which what waits says it comes after (1023). None where it is otherwise's, which Next goes before. */
export const ruleAhead = (day: Wire["Day"] | undefined): number | null =>
  (day === undefined || day.rule_on === null || day.rules[day.rule_on]?.when.kind === "otherwise" ? null : day.rule_on);

export const afterRule = (ctx: ScreenContext, at: number): string => ctx.word("rule_after_n", { n: String(at + 1) });

/** Whose round the one before the rules goes after, by name (914). */
export const afterRound = (row: Row): string | null => ("after_job" in row ? row.after_job?.name ?? null : null);

/** It has the one place before the rules (914). */
const first = (row: Row): boolean => "before_rules" in row && row.before_rules;

/** The rows that stay where they stand: a job under way, with some waiting or none, the one before the rules, and what only a picked
 *  answer can change. */
export const fixedRows = (rows: readonly Row[], on: number | null): ReadonlySet<number> =>
  new Set(rows.flatMap((r, i) => (stays(r) || picked(r) || first(r) || i === on && r.kind !== "mix" ? [i] : [])));

/** Nothing of it can be taken out. */
export const onlyRead = (row: Row, on: boolean): boolean => stays(row) || picked(row) || waiting(row, on) <= 0;

/** The entry at `from` taken out and put back at `to`; those at `fixed` stay, and the others move among themselves. */
function moved<T>(entries: readonly T[], fixed: ReadonlySet<number>, from: number, to: number): T[] {
  const next = entries.filter((_, i) => !fixed.has(i)), among = (at: number): number => at - [...fixed].filter((i) => i < at).length;
  next.splice(among(to), 0, ...next.splice(among(from), 1));
  for (const at of [...fixed].sort((a, b) => a - b)) next.splice(at, 0, entries[at]!);
  return next;
}

export const placed = (rows: readonly Row[], fixed: ReadonlySet<number>, from: number, to: number): SetQueue => setQueue(moved(rows.map(entryOf), fixed, from, to));

/** One more of a card in Next, a trip of the player's own too: on the last entry if that is the same job and no answer picked it, or else as a new one at the end. */
export function withCard(view: View, card: Wire["Card"]): SetQueue | null {
  if (card.queue_as === null && !card.may_queue && card.in_next === 0) return null;
  const kind = card.queue_as === "run" ? "run" as const : "tap" as const;
  const rows = view.queued.map(entryOf), last = view.queued.at(-1);
  const joins = last !== undefined && last.kind === kind && last.card === card.card && !last.before_rules && !(last.kind === "tap" && last.answered);
  const entry = { kind, card: card.card, times: joins ? last.times + 1 : 1, before_rules: false };
  return setQueue([...(joins ? rows.slice(0, -1) : rows), entry]);
}

export function goalWords(ctx: ScreenContext, goal: Goal): string {
  if (goal.kind === "store") return ctx.word("queue_store", { store: goal.name, n: itemsNeeded(goal.level_units) });
  if (goal.kind === "share") return ctx.word("queue_share", { store: goal.name, n: String(goal.share / 100) });
  return ctx.word("queue_skill", { skill: goal.name, n: String(goal.level) });
}

/** A row's name, with how many of the job wait where there is more than one. */
export const rowName = (ctx: ScreenContext, row: Row, on: boolean): string => {
  if (row.kind === "mix") return ctx.word("queue_until", { mix: row.name, goal: goalWords(ctx, row.until) });
  const times = waiting(row, on);
  return times > 1 ? ctx.word("queue_times", { card: row.name, n: String(times) }) : row.name;
};

/** What each entry is, with a count where the same one is in the queue twice. */
export function keysOf(rows: readonly Row[]): string[] {
  const seen = new Map<string, number>();
  return rows.map((r) => {
    const what = r.kind === "tap" ? `tap ${r.card}` : r.kind === "run" ? `run ${r.card}` : r.kind === "hours" ? `hours ${r.source}` : `mix ${r.mix} ${JSON.stringify(r.until)}`;
    const own = first(r) ? `${what} first` : what;
    const n = (seen.get(own) ?? 0) + 1;
    seen.set(own, n);
    return `${own} ${n}`;
  });
}

/** One that waits taken off the row of this key, and the row with the last. Null when it is gone, or none of it waits. */
export function oneOff(rows: readonly Row[], on: number | null, key: string): SetQueue | null {
  const at = whereNow(rows, key), row = rows[at];
  if (!row || onlyRead(row, at === on)) return null;
  if (row.kind === "mix" || row.kind === "hours" || row.times === 1) return without(rows, at);
  return setQueue(rows.map((r, i) => entryOf(i === at ? { ...row, times: row.times - 1 } : r)));
}

/** The entry of this key put where the entry of the key `to` is, or null when either is gone or stays, or they are one. */
export function movedKey(rows: readonly Row[], on: number | null, key: string, to: string): SetQueue | null {
  const from = whereNow(rows, key), at = whereNow(rows, to), fixed = fixedRows(rows, on);
  return from < 0 || at < 0 || from === at || fixed.has(from) || fixed.has(at) ? null : placed(rows, fixed, from, at);
}

/** The entry of this key one place up or down, past those that stay, or null at an end. */
export function steppedKey(rows: readonly Row[], on: number | null, key: string, way: -1 | 1): SetQueue | null {
  const from = whereNow(rows, key), fixed = fixedRows(rows, on);
  let to = from + way;
  while (fixed.has(to)) to += way;
  return from < 0 || fixed.has(from) || to < 0 || to >= rows.length ? null : placed(rows, fixed, from, to);
}

/** Where the entry of this key is now, or -1. Copies of one entry are the same thing, so the last one left stands in for another. */
function whereNow(rows: readonly Row[], key: string): number {
  const what = (k: string): string => k.slice(0, k.lastIndexOf(" "));
  const keys = keysOf(rows), at = keys.indexOf(key);
  return at >= 0 ? at : keys.reduce((last, k, i) => (what(k) === what(key) ? i : last), -1);
}
