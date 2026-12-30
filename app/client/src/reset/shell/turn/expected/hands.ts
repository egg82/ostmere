// The hands put on a job, as the page can know it before the server has said so: the row under way, the tile's bar for the time the
// tile itself says, and the other jobs kept by it. What it takes and brings isn't known here.
import { type Card, hasHands, shortBy, workersOf } from "../../../work/facts";
import { waitingIn, type Row } from "../../../queue/entries";
import type { View } from "../../screen";

const S = 1000;
/** One that no mix can have goes on by itself. */
export const byHand = (card: Card): boolean => card.queue_as === "run" || card.queue_as === "tap" && card.mixable;

/** The count on each tile, of the rows there are now. */
export const counted = (view: View): View => ({ ...view, cards: view.cards.map((c) => {
  const on = view.queued_on === null ? undefined : view.queued[view.queued_on];
  const n = waitingIn(view, c.card) + (on && "card" in on && on.card === c.card ? 1 : 0);
  return n === c.in_next ? c : { ...c, in_next: n };
}) });

/** With no work it is over with the tap, and what then stands there only the server knows. */
export const atOnce = (card: Card): boolean => card.queue_as === "tap" && card.work === 0;

/** Its bar from `now`, as long as the tile says a tap of it takes, in the opening its work; none where what it makes has no room. A round begins anew; of a job with an end, what is done stays done. */
function begun(card: Card, now: number): Card {
  const takes = card.no_room ? null : card.tap_takes ?? (card.work || null), whole_ms = card.progress?.whole_ms ?? card.work * S;
  const done_ms = card.queue_as === "run" ? 0 : card.progress?.done_ms ?? 0;
  const all = takes === null ? null : card.rest_takes ?? takes;   // of a build a tap takes one step, and its bar is the whole of it
  return {
    ...card, blocked: null, may_queue: false, one_tap: null, tap_takes: null, ready_at: all && now + all, step_ends_at: takes && now + takes,
    group: card.group === "could_start" ? "under_way" : card.group, nobody_on: false, cuts_in: false,
    progress: all ? { since: now, done_ms, gain_ms: Math.ceil((whole_ms - done_ms) / all), whole_ms } : card.progress,
  };
}

/** Set going, with a bar as long as its work. */
export const byItself = (card: Card, now: number): Card => ({ ...begun({ ...card, tap_takes: card.work }, now), step_ends_at: null });

/** The mix's own round of it stops with the mix, and its fill where nobody else does it. */
const left = (card: Card, others: boolean): Card => ({ ...card, fill: others ? card.fill : null, ready_at: null, step_ends_at: null, progress: card.queue_as === "run" || !card.progress ? null : { ...card.progress, gain_ms: 0 } });

/** The first row's job has the hands from `now`. */
export function handsTo(view: View, id: string, now: number): View {
  const [mine, ...others] = view.days, cure = view.cards.find((c) => c.card === id)?.cuts_in === true;
  if (!mine) return view;
  const said = view.cards.find((c) => c.blocked && c.blocked.short.length + c.blocked.unmet.length + c.blocked.waits_for.length === 0)?.blocked?.reason ?? "";
  const busy: Card["blocked"] = { reason: said, unmet: [], halves: [], short: [], waits_for: [], unfelt: null };
  const next: View = { ...view, days: [{ ...mine, job: id, running: null }, ...others], queued_on: 0, queued_can: true };
  // what others do of the same job goes by no bar of its own
  const stopped = (c: Card): boolean => mine.job === c.card || c.queue_as === "run" && workersOf({ ...view, days: [mine] }, c.card).length > 0;
  return counted({ ...next, cards: view.cards.map((c) => {
    if (c.card === id) return begun(c, now);
    const card = stopped(c) ? left(c, workersOf(next, c.card).length > 0) : c;
    return byHand(c) && (cure || !c.cuts_in) && !c.blocked ? { ...card, blocked: busy, may_queue: true, one_tap: null, cuts_in: false } : card;
  }) });
}

/** The first that waits gets free hands at once, if nothing keeps it. */
export function taken(view: View, now: number): View {
  const row: Row | undefined = view.queued[0], card = row && "card" in row ? view.cards.find((c) => c.card === row.card) : undefined;
  if (!card || view.queued_on !== null || hasHands(view) || !byHand(card) || card.blocked || card.price.some((p) => shortBy(p) > 0)) return counted(view);
  return handsTo(view, card.card, now);
}
