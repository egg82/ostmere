// The line that fills while a card is under way. It fills by itself between views, and is begun again only for another job. With nobody
// on the card it stands at the share that is done. An everyday job never ends: under the mix its bar goes round, once for each fill (851).
import { el } from "../../ui/dom";
import { heldAt, UNITS_PER_ITEM } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";
import { everyDay } from "./every/day";
import { atHour, type Card, endsOf, handsOn, underWay, worked } from "./facts";

/** A fill that takes fewer seconds than this would flicker: the bar stands full instead. */
const SHORTEST = 2;

/** How much of it is filled. A round of the mix goes at its share's pace, so its seconds left aren't its work left. */
function doneOf(card: Card, view: View, ends: number, left: number): number {
  if (card.done_work === null) return Math.max(0, 1 - left / card.work);
  return 1 - (1 - card.done_work / card.work) * left / Math.max(1, ends - view.at);
}

export function timeBar(ctx: ScreenContext): { node: HTMLElement; draw(card: Card, view: View): void } {
  const node = el("span", "card-track");
  node.setAttribute("aria-hidden", "true");
  let until: number | null = null;
  let turning = "";

  /** Where the server says the job stands in its fill, going on at its pace, or still at none. Nothing where it sends none. */
  function turn(fill: Card["fill"]): void {
    if (!fill) { turning = ""; node.replaceChildren(); return; }
    const takes = UNITS_PER_ITEM / fill.rate, done = heldAt(fill, ctx.now()) % UNITS_PER_ITEM / UNITS_PER_ITEM;
    node.style.setProperty("--done", String(done));   // the still form, for reduced motion
    const same = JSON.stringify(fill);
    if (turning === same) return;
    turning = same;
    if (!fill.rate) { node.replaceChildren(el("span", "card-fill still")); return; }
    if (takes < SHORTEST) { node.replaceChildren(el("span", "card-fill whole")); return; }
    const bar = el("span", "card-fill turns");
    bar.style.setProperty("--from", "0");
    bar.style.setProperty("--left", `${takes}s`);
    bar.style.animationDelay = `${-done * takes}s`;
    node.replaceChildren(bar);
  }

  return {
    node,
    draw: (card, view) => {
      // the player's own round of one runs to its end once, as in the opening (854)
      if (everyDay(card) && !handsOn(view, card)) { until = null; turn(card.fill); return; }
      turning = "";
      if (atHour(view, card)) {
        until = null;
        node.replaceChildren(el("span", "card-fill whole"));
        return;
      }
      const ends = endsOf(view, card);
      if (card.work > 0 && card.done_work !== null && underWay(view, card) && !worked(view, card)) {
        until = null;
        node.style.setProperty("--done", String(card.done_work / card.work));
        node.replaceChildren(el("span", "card-fill still"));
        return;
      }
      if (ends === null || card.work === 0) { until = null; node.replaceChildren(); return; }
      const left = Math.max(0, ends - ctx.now()), done = String(doneOf(card, view, ends, left));
      node.style.setProperty("--done", done);   // the still form, for reduced motion
      if (until === ends) return;
      until = ends;
      const fill = el("span", "card-fill");
      fill.style.setProperty("--from", done);
      fill.style.setProperty("--left", `${left}s`);
      node.replaceChildren(fill);
    },
  };
}
