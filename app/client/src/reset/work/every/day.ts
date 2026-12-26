// What the block of the everyday jobs says of one of them (SC24): its share of the day, what it brings for an hour of work, and
// whether it waits.
import { OUT, THIRD } from "../../mixes/keys";
import { rowSaid, shared } from "../../mixes/facts";
import { PERCENT, shareIn } from "../../mixes/shares";
import type { ScreenContext, View } from "../../shell/screen";
import { atHour, type Card, handsOn, shortBy, worked } from "../facts";

/** With more than this in the block, those with no share fold into one row. */
export const MOST_OPEN = 8;

export const everyDay = (card: Card): boolean => card.group === "every_day";
/** It works by itself: no mix takes it. */
const alone = (card: Card): boolean => everyDay(card) && !card.mixable;

/** Its share of the mix that runs on the player's day, through every mix inside. */
export function shareNow(view: View, card: string): number {
  return shareIn(view.mixes, running(view), card);
}

const running = ({ days: [mine] }: View): string | null => mine?.running ?? mine?.active ?? null;

/** The share that a key of a share stands for. */
export const keyShare = (key: number): number => (key === 33 ? THIRD : key === OUT ? 0 : key * PERCENT);

/** The line where another card has its time. */
export function shareSaid(ctx: ScreenContext, view: View, card: Card): string {
  if (alone(card)) return ctx.word("share_itself");
  const share = shareNow(view, card.card);
  return share > 0 ? ctx.word("share_day", { n: rowSaid(view.mixes, running(view), card.card) ?? shared(share) }) : ctx.word("share_none");
}

/** The card as its tile reads it: a job that is done round after round asks and brings by the hour (SC46). A line's card has what one
 *  round of it asks and gives (854). */
export const byHour = (card: Card): Card => (everyDay(card) && card.queue_as !== "run" && card.round_hour ? { ...card, hour: card.round_hour, price: [] } : card);

/** A store is short, or all it makes is full. Never for having no share. */
export function waits(view: View, card: Card): boolean {
  if (alone(card)) return false;
  // a round that the hands are on has paid its price
  const short = !atHour(view, card) && (card.hour?.price.some((p) => shortBy(p) > 0) ?? false)
    || !handsOn(view, card) && (card.price.some((p) => shortBy(p) > 0) || (card.blocked?.short.length ?? 0) > 0);
  return short || card.no_room && !worked(view, card) || card.unmet_need !== null || card.cannot_go.length > 0;
}

/** Those that fold as the page is opened. */
export function folding(view: View, cards: readonly Card[]): Set<string> {
  const block = cards.filter(everyDay);
  return new Set(block.length > MOST_OPEN ? block.filter((c) => !alone(c) && shareNow(view, c.card) === 0).map((c) => c.card) : []);
}
