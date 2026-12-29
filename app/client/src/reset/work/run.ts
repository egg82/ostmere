// What one more of a job by a tap asks for: the hands do it at once where they are free or only the mix has them, or else it goes in Next.
import type { Wire } from "../../api/reset";
import { entryOf, setQueue, withCard } from "../queue/entries";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";
import { cantStart } from "./every/day";
import { byLoad, handsOn, hasHands, inHand, onlyShares, shortBy, underWay } from "./facts";

type Card = Wire["Card"];

/** Start on a card that is a line of the mix: one in front of Next, on the first entry where that is this line's. Null: it can't be. */
export function runOnce(view: View, card: Card): Action | null {
  return card.queue_as !== "run" || card.blocked ? null : inFront(view, card);
}

function inFront(view: View, card: Card): Action {
  const rows = view.queued.map(entryOf), first = rows[0];
  const joins = first?.kind === "run" && first.card === card.card && !first.before_rules;
  return setQueue([{ kind: "run", card: card.card, times: joins ? first.times + 1 : 1, before_rules: false }, ...(joins ? rows.slice(1) : rows)], true);
}

/** The card at the end of Next. What is begun of it, by others too, is taken up where it stands. */
export const inNext = (view: View, card: Card): Action | null => withCard(view, card);

/** One more by a tap while the hands are busy: in Next, but under a rule it is sent as a tap, and the server gives it the one place
 *  before the rules where that is free (914). */
function tappedNext(view: View, card: Card): Action | null {
  const next = inNext(view, card), day = view.days[0];
  if (!next || !day || day.job === null || day.rule_on === null) return next;
  return card.queue_as === "run" ? inFront(view, card) : { kind: "send", card: card.card, person_ids: [] };
}

/** It waits its turn in Next. */
export const waits = (view: View, card: Card): boolean => view.queued.some((q, n) => "card" in q && q.card === card.card && n !== view.queued_on);

/** Other work has the hands, and nothing else keeps it. */
export const handsBusy = (view: View, card: Card): boolean => !card.no_room && card.blocked !== null
  && [card.blocked.short, card.blocked.unmet, card.blocked.waits_for].every((x) => x.length === 0) && inHand(view) !== undefined;

/** It needs no hands and is short of what it takes: from Next it gathers that, and starts by itself (1101). */
const gathers = (view: View, card: Card): boolean => card.may_queue && card.blocked === null && card.one_tap === "start"
  && !underWay(view, card) && card.price.some((p) => shortBy(p) > 0);

/** What a tap of it sends while other work has the hands, or while it has yet to gather: its place in Next. Null where neither is what
 *  keeps it, or it can't go there. */
export const tapInNext = (view: View, card: Card): Action | null =>
  (card.may_queue && !byLoad(card) && (handsBusy(view, card) || gathers(view, card)) ? inNext(view, card) : null);

/** Who goes, or a setting, comes before the start. */
const asksFirst = (card: Card): boolean => card.settings.length > 0 || card.most > 0;

/** A job for others with one person to pick: there is nothing to pick, so the tap starts it. */
const onlyOne = (view: View, card: Card): boolean => card.most === 1 && card.one_tap === "start" && view.others_jobs.includes(card.card);

export function startOf(view: View, card: Card): Action | null {
  // taking up what was left asks nothing again: its settings were read as the stage started
  if (onlyShares(card) || card.blocked !== null || asksFirst(card) && !card.nobody_on && !onlyOne(view, card)) return null;
  // short of a store before anything is begun, it opens with what is short (775)
  if (!underWay(view, card) && card.price.some((p) => shortBy(p) > 0)) return null;
  return runOnce(view, card) ?? (card.one_tap === "start" ? { kind: "send", card: card.card, person_ids: [] } : null);
}

/** A job has the hands, by whoever's doing, and this one needs them: they don't go to it now, whatever its tap sends,
 *  unless it cuts in (SC23). */
export const forLater = (view: View, card: Card): boolean => (card.queue_as === "run" || card.queue_as === "tap") && !card.cuts_in && hasHands(view) !== undefined;

/** What a tap of its row sends, and whether the hands go to it now. Null: the tap opens it. */
export function oneMore(view: View, card: Card): { starts: boolean; action: Action } | null {
  // the hands are on it, and asked what it asks already
  if (handsOn(view, card)) {
    const action = tappedNext(view, card);
    return action && { starts: false, action };
  }
  if (gathers(view, card) && !asksFirst(card)) {
    const action = inNext(view, card);
    return action && { starts: false, action };
  }
  if (cantStart(view, card)) return null;
  const start = startOf(view, card);
  if (start) return { starts: !forLater(view, card), action: start };
  const next = onlyShares(card) || asksFirst(card) && !card.nobody_on || !tapInNext(view, card) ? null : tappedNext(view, card);
  return next && { starts: false, action: next };
}
