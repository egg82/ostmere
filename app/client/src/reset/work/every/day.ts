// What the block of the everyday jobs knows of one of them (SC24): its share of the day, and whether it waits.
import { OUT, THIRD } from "../../mixes/keys";
import { PERCENT, shareIn } from "../../mixes/shares";
import type { View } from "../../shell/screen";
import { atHour, type Card, handsOn, lies, shortBy, underWay } from "../facts";

/** With more than this in the block, those with no share fold into one row. */
export const MOST_OPEN = 8;

export const everyDay = (card: Pick<Card, "group">): boolean => card.group === "every_day";
/** No mix takes it, as one that is laid a load at a time: it has no share, and never folds. */
export const alone = (card: Card): boolean => everyDay(card) && !card.mixable;

/** Its share of the mix that runs on the player's day, through every mix inside. */
export function shareNow(view: View, card: string): number {
  return shareIn(view.mixes, running(view), card);
}

const running = ({ days: [mine] }: View): string | null => mine?.running ?? mine?.active ?? null;

/** The share that a key of a share stands for. */
export const keyShare = (key: number): number => (key === 33 ? THIRD : key === OUT ? 0 : key * PERCENT);

/** A store is short, all it makes is full, or it is for a need that nobody can have. Never for having no share. */
export function waits(view: View, card: Card): boolean {
  // a round that the hands are on has paid its price, and so has a load that lies there
  const short = !atHour(view, card) && (card.hour?.price.some((p) => shortBy(p) > 0) ?? false)
    || !handsOn(view, card) && !lies(card) && (card.price.some((p) => shortBy(p) > 0) || (card.blocked?.short.length ?? 0) > 0);
  return short || (card.blocked?.waits_for.includes("unfelt") ?? false) || card.no_room && !handsOn(view, card) || card.unmet_need !== null || card.cannot_go.length > 0;
}

/** Something other than the hands keeps it from being started: its tile is dimmed, and a tap of it opens it (992). */
export const cantStart = (view: View, card: Card): boolean =>
  everyDay(card) ? waits(view, card) : !underWay(view, card) && card.price.some((p) => shortBy(p) > 0);

/** Those that fold as the page is opened. */
export function folding(view: View, cards: readonly Card[]): Set<string> {
  const block = cards.filter(everyDay);
  return new Set(block.length > MOST_OPEN ? block.filter((c) => !alone(c) && shareNow(view, c.card) === 0).map((c) => c.card) : []);
}
