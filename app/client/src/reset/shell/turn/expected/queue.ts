// Next after the player's own change to it. The server keeps what only it moves where it stands: the row under way and what an answer picked.
import { type Entry, entryOf, type Row, setQueue, stays, withCard } from "../../../queue/entries";
import { type Card, hasHands, hoursOn } from "../../../work/facts";
import type { Action } from "../../actions";
import type { View } from "../../screen";
import { atOnce, byHand, byItself, counted, handsTo, taken } from "./hands";

type SetQueue = Extract<Action, { kind: "set_queue" }>;

/** The job alone: how many times is no part of which row it is. */
const what = (e: Entry): string => JSON.stringify(e.kind === "mix" ? e : [e.kind, e.card, e.before_rules]);

function made(view: View, entry: Entry): Row | null {
  const card = entry.kind === "mix" ? undefined : view.cards.find((c) => c.card === entry.card);
  if (entry.kind === "mix" || !card) return null;
  const same = { card: card.card, name: card.name, times: entry.times, before_rules: entry.before_rules, after_job: null, lacks: [], kept_stores: [], held: null };
  return entry.kind === "run" ? { kind: "run", ...same, done_work: 0, work: card.work, left_s: card.tap_takes } : { kind: "tap", ...same, answered: false, ready: false, all_day: false, left_s: null, starts_at: null, back_at: null };
}

/** Null: something in it isn't known here. */
function listed(view: View, queue: readonly Entry[]): View | null {
  const had = view.queued.map((row, at) => ({ row, at, entry: entryOf(row) })), rows: Row[] = [];
  const on = view.queued_on === null ? undefined : view.queued[view.queued_on];
  let now: Row | undefined;
  for (const entry of queue) {
    const at = had.findIndex((h) => h.entry && what(h.entry) === what(entry)), was = at < 0 ? undefined : had.splice(at, 1)[0]!.row;
    const row = was ? "times" in was && entry.kind !== "mix" ? { ...was, times: entry.times } : was : made(view, entry);
    if (!row) return null;
    if (was && was === on) now = row;
    rows.push(row);
  }
  for (const { row, at } of had) if (row === on || stays(row) || row.kind === "hours" || row.kind === "tap" && row.answered) {
    rows.splice(at, 0, row);
    if (row === on) now = row;
  }
  return { ...view, queued: rows, queued_on: now ? rows.indexOf(now) : null };
}

/** One more of it by a tap: at once where the hands are free or it cuts in, or else last, or in the one place before the rules (914). */
export function tapped(view: View, card: Card, now: number): View {
  if (!byHand(card)) return { ...view, cards: view.cards.map((c) => (c === card ? byItself(c, now) : c)) };
  const day = view.days[0], kind = card.queue_as === "run" ? "run" : "tap", rows = view.queued.map(entryOf);
  const entry = { kind, card: card.card, times: 1, before_rules: false } as const;
  if (!hasHands(view) || card.cuts_in) {
    const first = made(view, entry), joins = view.queued[0];
    if (!first || atOnce(card)) return view;
    const with1 = joins?.kind === kind && joins.card === card.card && !joins.before_rules && view.queued_on === null
      ? [{ ...joins, times: joins.times + 1 }, ...view.queued.slice(1)] : [first, ...view.queued];
    return handsTo({ ...view, queued: with1 }, card.card, now);
  }
  const job = view.cards.find((c) => c.card === day?.job);
  // a step of an answer's hours holds it off as a rule's round does, and no rule's job is named then
  const hours = hoursOn(view) !== undefined;
  if (day && (hours || day.rule_on !== null && job) && !rows.some((r) => r && r.kind !== "mix" && r.before_rules)) {
    const row = made(view, { ...entry, before_rules: true }), at = view.queued_on === null ? 0 : view.queued_on + 1;
    if (!row) return view;
    return counted({ ...view, queued: [...view.queued.slice(0, at), { ...row, after_job: hours ? null : { id: job!.card, name: job!.name } } as Row, ...view.queued.slice(at)] });
  }
  const last = withCard(view, card);
  return last ? counted(listed(view, last.queue) ?? view) : view;
}

export function queued(view: View, { queue, tapped: starts }: SetQueue, now: number): View {
  const [first, ...rest] = queue, card = first?.kind === "run" ? view.cards.find((c) => c.card === first.card) : undefined;
  if (!starts || first?.kind !== "run" || !card) {
    const next = listed(view, queue), had = view.queued.map(entryOf);
    // one that waited already while the hands were free is kept by something
    return !next ? view : first && had.some((e) => e && what(e) === what(first)) ? counted(next) : taken(next, now);
  }
  const others = listed(view, setQueue([...(first.times > 1 ? [{ ...first, times: first.times - 1 }] : []), ...rest]).queue);
  return others ? tapped(others, card, now) : view;
}
