// The line that fills while a card is under way. It fills by itself between views, and is begun again only for another job. With nobody
// on the card it stands at the share that is done. An everyday job never ends: under the mix its bar goes round, once for each fill (851).
import { el } from "../../ui/dom";
import { drawnNow } from "../motion/endless";
import { heldAt, UNITS_PER_ITEM } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";
import { everyDay } from "./every/day";
import { atHour, barEnds, byLoad, type Card, handsOn, type Job, shareDone } from "./facts";

/** A fill that takes fewer seconds than this would flicker: the bar stands full instead. */
const SHORTEST = 2;
/** How far the server's end may be from the page's own for the same fill: the way there and back, in whole seconds (live's p90 is 0.9 s). */
const DRIFT_S = 2;
/** A bar has this many marks at most (898). */
const MOST_MARKS = 48;

export function timeBar(ctx: ScreenContext): { node: HTMLElement; draw(card: Job, view: View): void } {
  const node = el("span", "card-track");
  node.setAttribute("aria-hidden", "true");
  let until: number | null = null;
  let turning = "";

  /** Where the server says the job stands in its fill, going on at its pace, or still at none. Nothing where it sends none.
   *  `once`: the fill of a load, which ends when full and doesn't begin again. */
  function turn(fill: Card["fill"], once: boolean): void {
    if (!fill) { turning = ""; node.replaceChildren(); return; }
    const takes = UNITS_PER_ITEM / fill.rate, held = heldAt(fill, ctx.now()), done = (once ? Math.min(held, UNITS_PER_ITEM) : held % UNITS_PER_ITEM) / UNITS_PER_ITEM;
    node.style.setProperty("--done", String(done));   // the still form, for reduced motion
    const same = JSON.stringify(fill);
    if (turning === same) return;
    turning = same;
    if (!fill.rate) { node.replaceChildren(el("span", "card-fill still")); return; }
    if (takes < SHORTEST) { node.replaceChildren(el("span", "card-fill whole")); return; }
    const bar = el("span", once ? "card-fill" : "card-fill turns");
    bar.style.setProperty("--from", once ? String(done) : "0");
    bar.style.setProperty("--left", `${once ? takes * (1 - done) : takes}s`);
    if (!once) bar.style.animationDelay = `${-done * takes}s`;
    drawnNow(bar);
    node.replaceChildren(bar);
  }

  /** A mark at each step's end, over whatever fill there is (898). */
  const marks = el("span", "card-notches");
  function notch(steps: number | null): void {
    if (steps === null || steps < 2) { marks.remove(); return; }
    marks.style.setProperty("--steps", String(Math.min(steps, MOST_MARKS)));
    if (node.lastElementChild !== marks) node.append(marks);
  }

  function fillOf(card: Job, view: View): void {
    // the player's own round of one runs to its end once, as in the opening (854)
    if (everyDay(card) && !handsOn(view, card)) { until = null; turn(card.fill, byLoad(card)); return; }
    turning = "";
    if (atHour(view, card)) {
      until = null;
      node.replaceChildren(el("span", "card-fill whole"));
      return;
    }
    const ends = barEnds(card);
    if (!card.progress || ends === null) {
      until = null;
      if (!card.progress) { node.replaceChildren(); return; }
      node.style.setProperty("--done", String(shareDone(card, ctx.now())));
      node.replaceChildren(el("span", "card-fill still"));
      return;
    }
    const left = Math.max(0, ends - ctx.now()), done = String(shareDone(card, ctx.now()));
    node.style.setProperty("--done", done);   // the still form, for reduced motion
    if (until !== null && (until === ends || until > ctx.now() && Math.abs(until - ends) <= DRIFT_S) && node.querySelector(".card-fill")) return;   // begun by the press, it goes on over the answer
    until = ends;
    const fill = el("span", "card-fill");
    fill.style.setProperty("--from", done);
    fill.style.setProperty("--left", `${left}s`);
    drawnNow(fill);
    node.replaceChildren(fill);
  }

  return {
    node,
    draw: (card, view) => {
      fillOf(card, view);
      notch(card.steps);
    },
  };
}
