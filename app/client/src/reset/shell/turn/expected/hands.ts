// The hands put on a job, as the page can know it before the server has said so: the row under way, the tile's bar for the time the
// tile itself says, and the other jobs kept by it. What it takes and brings isn't known here.
import { barEnds, type Card, hasHands, shortBy, workersOf } from "../../../work/facts";
import { waitingIn, type Row } from "../../../queue/entries";
import type { View } from "../../screen";

const S = 1000;
const needsHands = (card: Card): boolean => card.queue_as === "run" || card.queue_as === "tap";

/** The count on each tile, of the rows there are now. */
export const counted = (view: View): View => ({ ...view, cards: view.cards.map((c) => {
  const on = view.queued_on === null ? undefined : view.queued[view.queued_on];
  const n = waitingIn(view, c.card) + (on && "card" in on && on.card === c.card ? 1 : 0);
  return n === c.in_next ? c : { ...c, in_next: n };
}) });

/** Its bar from `now`, as long as the tile says a tap of it takes. A round begins anew; of a job with an end, what is done stays done. */
function begun(card: Card, now: number): Card {
  const takes = card.tap_takes, whole_ms = card.progress?.whole_ms ?? card.work * S;
  const done_ms = card.queue_as === "run" ? 0 : card.progress?.done_ms ?? 0;
  const ends = takes === null ? null : now + takes;
  return {
    ...card, blocked: null, may_queue: false, one_tap: null, tap_takes: null, ready_at: ends, step_ends_at: (card.steps ?? 1) > 1 ? null : ends,
    group: card.group === "every_day" ? card.group : "under_way", nobody_on: false,
    progress: takes ? { since: now, done_ms, gain_ms: Math.ceil((whole_ms - done_ms) / takes), whole_ms } : card.progress,
  };
}

/** The mix's own round of it stops with the mix. */
const left = (card: Card): Card => ({ ...card, ready_at: null, step_ends_at: null, progress: card.queue_as === "run" || !card.progress ? null : { ...card.progress, gain_ms: 0 } });

/** The first row's job has the hands from `now`. */
export function handsTo(view: View, id: string, now: number): View {
  const [mine, ...others] = view.days;
  if (!mine) return view;
  const said = view.cards.find((c) => c.blocked && c.blocked.short.length + c.blocked.unmet.length + c.blocked.waits_for.length === 0)?.blocked?.reason ?? "";
  const busy: Card["blocked"] = { reason: said, unmet: [], halves: [], short: [], waits_for: [], unfelt: null };
  const next: View = { ...view, days: [{ ...mine, job: id, running: null }, ...others], queued_on: 0, queued_can: true };
  const stopped = (c: Card): boolean => (barEnds(c) !== null || c.ready_at !== null) && c.back_at === null
    && (mine.job === c.card || workersOf(view, c.card).length > 0 && workersOf(next, c.card).length === 0);
  return counted({ ...next, cards: view.cards.map((c) => {
    if (c.card === id) return begun(c, now);
    const card = stopped(c) ? left(c) : c;
    return needsHands(c) && !c.cuts_in && !c.blocked ? { ...card, blocked: busy, may_queue: true, one_tap: null } : card;
  }) });
}

/** The first that waits gets free hands at once, if nothing keeps it. */
export function taken(view: View, now: number): View {
  const row: Row | undefined = view.queued[0], card = row && "card" in row ? view.cards.find((c) => c.card === row.card) : undefined;
  if (!card || view.queued_on !== null || hasHands(view) || !needsHands(card) || card.blocked || card.price.some((p) => shortBy(p) > 0)) return counted(view);
  return handsTo(view, card.card, now);
}
